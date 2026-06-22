-- ============================================================
-- PROJETO: Agente Comercial IA - Varejo
-- BASE: 500.000 vendas | 2020-2026 | 50 vendedores | 30 produtos
-- AUTOR: Roney Galan | github.com/RoneyGalan
-- ============================================================

-- Criar banco (rode separado se preferir)
-- CREATE DATABASE VarejoDB;
-- GO
-- USE VarejoDB;
-- GO

-- DIMENSÃO VENDEDORES
CREATE TABLE dim_vendedores (
    id_vendedor     INT PRIMARY KEY,
    nome            VARCHAR(100),
    regiao          VARCHAR(50),
    canal_principal VARCHAR(50),
    data_admissao   DATE
);
GO

-- DIMENSÃO PRODUTOS
CREATE TABLE dim_produtos (
    id_produto      INT PRIMARY KEY,
    produto         VARCHAR(100),
    categoria       VARCHAR(50),
    preco_unitario  DECIMAL(10,2)
);
GO

-- FATO VENDAS
CREATE TABLE fato_vendas (
    id_venda        INT PRIMARY KEY,
    data            DATE,
    ano             INT,
    mes             INT,
    dia_semana      VARCHAR(20),
    id_vendedor     INT,
    nome_vendedor   VARCHAR(100),
    regiao          VARCHAR(50),
    canal           VARCHAR(50),
    id_produto      INT,
    produto         VARCHAR(100),
    categoria       VARCHAR(50),
    quantidade      INT,
    preco_unitario  DECIMAL(10,2),
    valor_total     DECIMAL(10,2),
    FOREIGN KEY (id_vendedor) REFERENCES dim_vendedores(id_vendedor),
    FOREIGN KEY (id_produto)  REFERENCES dim_produtos(id_produto)
);
GO

-- ÍNDICES PARA PERFORMANCE
CREATE INDEX idx_vendas_data       ON fato_vendas(data);
CREATE INDEX idx_vendas_vendedor   ON fato_vendas(id_vendedor);
CREATE INDEX idx_vendas_produto    ON fato_vendas(id_produto);
CREATE INDEX idx_vendas_regiao     ON fato_vendas(regiao);
CREATE INDEX idx_vendas_canal      ON fato_vendas(canal);
CREATE INDEX idx_vendas_ano        ON fato_vendas(ano);
GO

-- VIEW: Vendas por ano e região
CREATE VIEW vw_vendas_ano_regiao AS
SELECT ano, regiao,
       SUM(valor_total)  AS faturamento,
       COUNT(*)          AS qtd_vendas,
       AVG(valor_total)  AS ticket_medio
FROM fato_vendas
GROUP BY ano, regiao;
GO

-- VIEW: Top vendedores
CREATE VIEW vw_top_vendedores AS
SELECT nome_vendedor, regiao, canal,
       SUM(valor_total)  AS faturamento_total,
       COUNT(*)          AS qtd_vendas,
       AVG(valor_total)  AS ticket_medio
FROM fato_vendas
GROUP BY nome_vendedor, regiao, canal;
GO

-- VIEW: Performance por categoria
CREATE VIEW vw_vendas_categoria AS
SELECT ano, mes, categoria,
       SUM(valor_total)   AS faturamento,
       SUM(quantidade)    AS unidades_vendidas
FROM fato_vendas
GROUP BY ano, mes, categoria;
GO
