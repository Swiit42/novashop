-- Copie brute de l'OLTP dans la base OLAP. Source des snapshots dbt.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.categories (
    categorie_id    INTEGER,
    libelle         VARCHAR(100),
    updated_at      TIMESTAMP,
    date_traitement TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.clients (
    client_id       INTEGER,
    nom             VARCHAR(100),
    prenom          VARCHAR(100),
    email           VARCHAR(255),
    telephone       VARCHAR(20),
    adresse         VARCHAR(255),
    ville           VARCHAR(100),
    code_postal     CHAR(5),
    date_naissance  DATE,
    updated_at      TIMESTAMP,
    date_traitement TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.produits (
    produit_id      INTEGER,
    libelle         VARCHAR(150),
    categorie_id    INTEGER,
    prix            NUMERIC(10,2),
    updated_at      TIMESTAMP,
    date_traitement TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.ventes (
    vente_id        INTEGER,
    date_vente      DATE,
    client_id       INTEGER,
    produit_id      INTEGER,
    quantite        INTEGER,
    montant         NUMERIC(12,2),
    date_traitement TIMESTAMP
);
