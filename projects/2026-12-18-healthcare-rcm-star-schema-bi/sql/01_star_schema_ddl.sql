-- ============================================================================
-- Day 06 (BI Track): Healthcare Outpatient Revenue Cycle Management (RCM)
-- Dimensional Star Schema DDL (ANSI SQL / SQLite / T-SQL compatible)
-- Grain: 1 row per patient encounter / claim submission (fact_patient_encounters)
-- ============================================================================

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,         -- YYYYMMDD surrogate key
    full_date    DATE NOT NULL UNIQUE,
    year         INTEGER NOT NULL,
    quarter      VARCHAR(2) NOT NULL,         -- Q1..Q4
    month_num    INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   VARCHAR(15) NOT NULL,
    year_month   CHAR(7) NOT NULL,            -- YYYY-MM
    day_of_week  VARCHAR(12) NOT NULL,
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_facility (
    facility_id            VARCHAR(10) PRIMARY KEY,
    facility_name          VARCHAR(80) NOT NULL,
    region                 VARCHAR(20) NOT NULL,
    facility_type          VARCHAR(30) NOT NULL,
    exam_rooms             INTEGER NOT NULL CHECK (exam_rooms > 0),
    monthly_fixed_overhead NUMERIC(12, 2) NOT NULL CHECK (monthly_fixed_overhead >= 0)
);

CREATE TABLE dim_service_line (
    service_id           VARCHAR(10) PRIMARY KEY,
    service_name         VARCHAR(80) NOT NULL,
    department           VARCHAR(40) NOT NULL,
    cpt_group            VARCHAR(10) NOT NULL,
    standard_charge      NUMERIC(10, 2) NOT NULL CHECK (standard_charge > 0),
    direct_clinical_cost NUMERIC(10, 2) NOT NULL CHECK (direct_clinical_cost >= 0),
    requires_prior_auth  INTEGER NOT NULL CHECK (requires_prior_auth IN (0, 1))
);

CREATE TABLE dim_payer (
    payer_id           VARCHAR(10) PRIMARY KEY,
    payer_name         VARCHAR(80) NOT NULL,
    payer_class        VARCHAR(30) NOT NULL,
    contract_rate      NUMERIC(5, 4) NOT NULL CHECK (contract_rate > 0 AND contract_rate <= 1),
    base_ar_days       INTEGER NOT NULL CHECK (base_ar_days >= 0),
    denial_risk_factor NUMERIC(5, 4) NOT NULL CHECK (denial_risk_factor >= 0 AND denial_risk_factor <= 1)
);

CREATE TABLE fact_patient_encounters (
    encounter_id           VARCHAR(20) PRIMARY KEY,
    date_key               INTEGER NOT NULL REFERENCES dim_date(date_key),
    facility_id            VARCHAR(10) NOT NULL REFERENCES dim_facility(facility_id),
    service_id             VARCHAR(10) NOT NULL REFERENCES dim_service_line(service_id),
    payer_id               VARCHAR(10) NOT NULL REFERENCES dim_payer(payer_id),
    claim_status           VARCHAR(20) NOT NULL CHECK (claim_status IN ('Paid_Full', 'Paid_Partial', 'Denied', 'Pending_AR')),
    denial_reason          VARCHAR(30) NOT NULL CHECK (denial_reason IN ('None', 'Missing_Prior_Auth', 'Coding_Mismatch', 'Eligibility_Expired', 'Timely_Filing')),
    units_billed           INTEGER NOT NULL CHECK (units_billed > 0),
    gross_charge           NUMERIC(12, 2) NOT NULL CHECK (gross_charge >= 0),
    contractual_adjustment NUMERIC(12, 2) NOT NULL CHECK (contractual_adjustment >= 0),
    net_expected_revenue   NUMERIC(12, 2) NOT NULL CHECK (net_expected_revenue >= 0),
    collected_amount       NUMERIC(12, 2) NOT NULL CHECK (collected_amount >= 0),
    direct_cost            NUMERIC(12, 2) NOT NULL CHECK (direct_cost >= 0),
    days_in_ar             INTEGER NOT NULL CHECK (days_in_ar >= 0),
    first_pass_clean       INTEGER NOT NULL CHECK (first_pass_clean IN (0, 1))
);

-- Star Schema foreign-key & slicing indexes
CREATE INDEX idx_fact_date     ON fact_patient_encounters(date_key);
CREATE INDEX idx_fact_facility ON fact_patient_encounters(facility_id);
CREATE INDEX idx_fact_service  ON fact_patient_encounters(service_id);
CREATE INDEX idx_fact_payer    ON fact_patient_encounters(payer_id);
CREATE INDEX idx_fact_status   ON fact_patient_encounters(claim_status, denial_reason);

-- Executive BI analytical view joining all four dimensions
CREATE VIEW vw_rcm_star_enriched AS
SELECT
    f.encounter_id,
    d.full_date,
    d.year_month,
    d.quarter,
    fac.facility_id,
    fac.facility_name,
    fac.region,
    svc.service_id,
    svc.service_name,
    svc.department,
    svc.requires_prior_auth,
    pay.payer_id,
    pay.payer_name,
    pay.payer_class,
    f.claim_status,
    f.denial_reason,
    f.units_billed,
    f.gross_charge,
    f.contractual_adjustment,
    f.net_expected_revenue,
    f.collected_amount,
    f.direct_cost,
    (f.collected_amount - f.direct_cost) AS contribution_margin,
    CASE
        WHEN f.claim_status = 'Denied' THEN (f.net_expected_revenue - f.collected_amount)
        ELSE 0.0
    END AS denial_leakage_usd,
    f.days_in_ar,
    f.first_pass_clean
FROM fact_patient_encounters f
JOIN dim_date d          ON f.date_key = d.date_key
JOIN dim_facility fac    ON f.facility_id = fac.facility_id
JOIN dim_service_line svc ON f.service_id = svc.service_id
JOIN dim_payer pay       ON f.payer_id = pay.payer_id;
