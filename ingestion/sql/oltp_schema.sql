-- Schéma de la base OLTP. Peut être relancé sans risque.
CREATE SCHEMA IF NOT EXISTS oltp;

CREATE TABLE IF NOT EXISTS oltp.categories (
    categorie_id    INTEGER      PRIMARY KEY,
    libelle         VARCHAR(100) NOT NULL CHECK (btrim(libelle) <> ''),
    updated_at      TIMESTAMP    NOT NULL,
    date_traitement TIMESTAMP    NOT NULL
);

CREATE TABLE IF NOT EXISTS oltp.clients (
    client_id       INTEGER      PRIMARY KEY,
    nom             VARCHAR(100) NOT NULL,
    prenom          VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    telephone       VARCHAR(20),
    adresse         VARCHAR(255),
    ville           VARCHAR(100),
    code_postal     CHAR(5)      NOT NULL CHECK (code_postal ~ '^[0-9]{5}$'),
    date_naissance  DATE,
    updated_at      TIMESTAMP    NOT NULL,
    date_traitement TIMESTAMP    NOT NULL
);

CREATE TABLE IF NOT EXISTS oltp.produits (
    produit_id      INTEGER       PRIMARY KEY,
    libelle         VARCHAR(150)  NOT NULL,
    categorie_id    INTEGER       NOT NULL REFERENCES oltp.categories (categorie_id),
    prix            NUMERIC(10,2) NOT NULL CHECK (prix > 0),
    updated_at      TIMESTAMP     NOT NULL,
    date_traitement TIMESTAMP     NOT NULL
);

CREATE TABLE IF NOT EXISTS oltp.ventes (
    vente_id        INTEGER       PRIMARY KEY,
    date_vente      DATE          NOT NULL,
    client_id       INTEGER       NOT NULL REFERENCES oltp.clients (client_id),
    produit_id      INTEGER       NOT NULL REFERENCES oltp.produits (produit_id),
    quantite        INTEGER       NOT NULL CHECK (quantite > 0),
    montant         NUMERIC(12,2) NOT NULL CHECK (montant > 0),
    date_traitement TIMESTAMP     NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_produits_categorie ON oltp.produits (categorie_id);
CREATE INDEX IF NOT EXISTS idx_ventes_client      ON oltp.ventes (client_id);
CREATE INDEX IF NOT EXISTS idx_ventes_produit     ON oltp.ventes (produit_id);
