-- ============================================================================
-- Relational Schema DDL: Hospitality Revenue Management, Channel Yield & RFM
-- Compatible with MySQL 8.0+, PostgreSQL 14+, and SQLite 3.35+
-- ============================================================================

DROP TABLE IF EXISTS fact_reservations;
DROP TABLE IF EXISTS dim_guests;
DROP TABLE IF EXISTS dim_channels;
DROP TABLE IF EXISTS dim_properties;

CREATE TABLE dim_properties (
    property_id    VARCHAR(10)    PRIMARY KEY,
    property_name  VARCHAR(80)    NOT NULL,
    property_tier  VARCHAR(25)    NOT NULL CHECK (property_tier IN ('Business', 'Resort', 'Extended_Stay', 'Airport_Transit')),
    region         VARCHAR(20)    NOT NULL,
    total_rooms    INT            NOT NULL CHECK (total_rooms > 0),
    base_adr_usd   DECIMAL(10, 2) NOT NULL CHECK (base_adr_usd > 0)
);

CREATE TABLE dim_channels (
    channel_id       VARCHAR(10)    PRIMARY KEY,
    channel_name     VARCHAR(60)    NOT NULL,
    channel_group    VARCHAR(20)    NOT NULL CHECK (channel_group IN ('Direct', 'B2B_Direct', 'OTA', 'Agency')),
    commission_rate  DECIMAL(5, 4)  NOT NULL CHECK (commission_rate >= 0 AND commission_rate < 1),
    cancel_policy    VARCHAR(30)    NOT NULL
);

CREATE TABLE dim_guests (
    guest_id       VARCHAR(12)   PRIMARY KEY,
    guest_name     VARCHAR(100)  NOT NULL,
    loyalty_tier   VARCHAR(20)   NOT NULL CHECK (loyalty_tier IN ('Platinum', 'Gold', 'Silver', 'Non_Member')),
    guest_segment  VARCHAR(20)   NOT NULL CHECK (guest_segment IN ('Corporate', 'Leisure', 'Group_Event')),
    country        CHAR(2)       NOT NULL,
    cohort_month   CHAR(7)       NOT NULL
);

CREATE TABLE fact_reservations (
    reservation_id         VARCHAR(12)    PRIMARY KEY,
    booking_date           DATE           NOT NULL,
    checkin_date           DATE           NOT NULL,
    guest_id               VARCHAR(12)    NOT NULL,
    property_id            VARCHAR(10)    NOT NULL,
    channel_id             VARCHAR(10)    NOT NULL,
    nights_booked          INT            NOT NULL CHECK (nights_booked > 0),
    rooms_count            INT            NOT NULL CHECK (rooms_count > 0),
    booking_lead_days      INT            NOT NULL CHECK (booking_lead_days >= 0),
    adr_usd                DECIMAL(10, 2) NOT NULL CHECK (adr_usd > 0),
    booked_gross_revenue   DECIMAL(12, 2) NOT NULL CHECK (booked_gross_revenue >= 0),
    realized_room_revenue  DECIMAL(12, 2) NOT NULL CHECK (realized_room_revenue >= 0),
    ancillary_revenue      DECIMAL(12, 2) NOT NULL CHECK (ancillary_revenue >= 0),
    commission_cost        DECIMAL(12, 2) NOT NULL CHECK (commission_cost >= 0),
    net_revenue            DECIMAL(12, 2) NOT NULL CHECK (net_revenue >= 0),
    lost_revenue           DECIMAL(12, 2) NOT NULL CHECK (lost_revenue >= 0),
    reservation_status     VARCHAR(20)    NOT NULL CHECK (reservation_status IN ('Checked_Out', 'Cancelled', 'No_Show')),
    cancellation_flag      BOOLEAN        NOT NULL,
    guest_nps              INT            NULL CHECK (guest_nps IS NULL OR (guest_nps >= 1 AND guest_nps <= 10)),
    FOREIGN KEY (guest_id)    REFERENCES dim_guests(guest_id),
    FOREIGN KEY (property_id) REFERENCES dim_properties(property_id),
    FOREIGN KEY (channel_id)  REFERENCES dim_channels(channel_id)
);

CREATE INDEX idx_res_checkin_prop   ON fact_reservations (checkin_date, property_id);
CREATE INDEX idx_res_guest_checkin  ON fact_reservations (guest_id, checkin_date);
CREATE INDEX idx_res_channel_status ON fact_reservations (channel_id, reservation_status);
