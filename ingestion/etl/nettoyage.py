from datetime import date

import pandas as pd

EMAIL_RE = r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}"
INTEGER_RE = r"\d+"
AMOUNT_TOLERANCE = 0.01


def read_csv(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def _squash_spaces(s: pd.Series) -> pd.Series:
    return s.str.split().str.join(" ")


def _empty_to_none(s: pd.Series) -> pd.Series:
    return s.where(s != "", None)


class _Sorter:

    def __init__(self, raw: pd.DataFrame):
        self.raw = raw
        self.rejects = []

    def reject(self, df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
        mask = mask.fillna(True).astype(bool)
        if mask.any():
            self.rejects.append(self.raw.loc[df.index[mask]].assign(motif=reason))
        return df[~mask]

    def deduplicate(self, df, key, order_by=None):
        if order_by:
            df = df.sort_values(order_by, kind="stable")
            duplicate = df.duplicated(key, keep="last")
        else:
            duplicate = df.duplicated(key, keep="first")
        return self.reject(df, duplicate, f"doublon sur {key} (version écartée)").sort_index()

    def result(self, df):
        columns = list(self.raw.columns) + ["motif"]
        rejects = pd.concat(self.rejects) if self.rejects else pd.DataFrame(columns=columns)
        return df.reset_index(drop=True), rejects.reset_index(drop=True)


def _integer(df, sorter, col):
    df = sorter.reject(df, ~df[col].str.fullmatch(INTEGER_RE), f"{col} non entier")
    return df.assign(**{col: df[col].astype(int)})


def _timestamp(df, sorter, col):
    value = pd.to_datetime(df[col], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    df = sorter.reject(df.assign(**{col: value}), value.isna(), f"{col} invalide")
    return df


def clean_categories(raw: pd.DataFrame):
    sorter = _Sorter(raw)
    df = raw.apply(lambda c: c.str.strip())
    df = _integer(df, sorter, "categorie_id")
    df["libelle"] = _squash_spaces(df["libelle"])
    df = sorter.reject(df, df["libelle"] == "", "libelle vide")
    df = _timestamp(df, sorter, "updated_at")
    df = sorter.deduplicate(df, "categorie_id", order_by="updated_at")
    return sorter.result(df[["categorie_id", "libelle", "updated_at"]])


def clean_clients(raw: pd.DataFrame):
    sorter = _Sorter(raw)
    df = raw.apply(lambda c: c.str.strip())
    df = _integer(df, sorter, "client_id")

    df["nom"] = _squash_spaces(df["nom"]).str.upper()
    df["prenom"] = _squash_spaces(df["prenom"]).str.title()
    df = sorter.reject(df, (df["nom"] == "") | (df["prenom"] == ""), "nom ou prenom vide")

    df["email"] = df["email"].str.lower()
    df = sorter.reject(df, ~df["email"].str.fullmatch(EMAIL_RE), "email invalide")

    df = sorter.reject(df, ~df["code_postal"].str.fullmatch(r"\d{5}"), "code_postal invalide")

    birth = pd.to_datetime(df["date_naissance"], format="%Y-%m-%d", errors="coerce")
    # Date vide acceptée, date fausse rejetée.
    df = sorter.reject(df, birth.isna() & (df["date_naissance"] != ""), "date_naissance invalide")
    df["date_naissance"] = birth.loc[df.index].dt.date.where(birth.loc[df.index].notna(), None)

    df = _timestamp(df, sorter, "updated_at")

    df["telephone"] = _empty_to_none(_squash_spaces(df["telephone"]))
    df["adresse"] = _empty_to_none(_squash_spaces(df["adresse"]))
    df["ville"] = _empty_to_none(_squash_spaces(df["ville"]))

    df = sorter.deduplicate(df, "client_id", order_by="updated_at")
    columns = ["client_id", "nom", "prenom", "email", "telephone", "adresse",
               "ville", "code_postal", "date_naissance", "updated_at"]
    return sorter.result(df[columns])


def clean_products(raw: pd.DataFrame, existing_categories: set):
    sorter = _Sorter(raw)
    df = raw.apply(lambda c: c.str.strip())
    df = _integer(df, sorter, "produit_id")
    df["libelle"] = _squash_spaces(df["libelle"])
    df = sorter.reject(df, df["libelle"] == "", "libelle vide")

    df = _integer(df, sorter, "categorie_id")
    df = sorter.reject(df, ~df["categorie_id"].isin(existing_categories), "categorie inexistante")

    price = pd.to_numeric(df["prix"], errors="coerce").round(2)
    df = sorter.reject(df.assign(prix=price), ~(price > 0), "prix absent ou non strictement positif")

    df = _timestamp(df, sorter, "updated_at")
    df = sorter.deduplicate(df, "produit_id", order_by="updated_at")
    return sorter.result(df[["produit_id", "libelle", "categorie_id", "prix", "updated_at"]])


def clean_sales(raw: pd.DataFrame, existing_clients: set, product_prices: dict,
                today: date | None = None):
    today = today or date.today()
    sorter = _Sorter(raw)
    df = raw.apply(lambda c: c.str.strip())
    df = _integer(df, sorter, "vente_id")

    day = pd.to_datetime(df["date_vente"], format="%Y-%m-%d", errors="coerce")
    df = sorter.reject(df, day.isna(), "date_vente invalide")
    df["date_vente"] = day.loc[df.index].dt.date
    df = sorter.reject(df, df["date_vente"] > today, "date_vente dans le futur")

    df = _integer(df, sorter, "client_id")
    df = sorter.reject(df, ~df["client_id"].isin(existing_clients), "client inexistant")
    df = _integer(df, sorter, "produit_id")
    df = sorter.reject(df, ~df["produit_id"].isin(product_prices.keys()), "produit inexistant")

    df = _integer(df, sorter, "quantite")
    df = sorter.reject(df, df["quantite"] <= 0, "quantite nulle")

    amount = pd.to_numeric(df["montant"], errors="coerce").round(2)
    expected = df["quantite"] * df["produit_id"].map(product_prices).astype(float)
    gap = (amount - expected).abs()
    df = sorter.reject(df.assign(montant=amount), ~(gap <= AMOUNT_TOLERANCE + 1e-9),
                       "montant different de quantite x prix")

    df = sorter.deduplicate(df, "vente_id")
    columns = ["vente_id", "date_vente", "client_id", "produit_id", "quantite", "montant"]
    return sorter.result(df[columns])
