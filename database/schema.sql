USE SEARS_DB;
GO

IF OBJECT_ID('dbo.users', 'U') IS NOT NULL
    DROP TABLE dbo.users;
GO

CREATE TABLE dbo.users (
    user_id          INT IDENTITY(1,1) PRIMARY KEY,
    first_name       NVARCHAR(50)  NOT NULL,
    last_name        NVARCHAR(50)  NOT NULL,
    email            NVARCHAR(255) NOT NULL UNIQUE,
    phone_number     NVARCHAR(20)  NOT NULL,
    username         NVARCHAR(50)  NOT NULL UNIQUE,
    password_hash    NVARCHAR(255) NOT NULL,
    role             NVARCHAR(20)  NOT NULL
        CONSTRAINT CK_users_role CHECK (role IN ('citizen','dispatcher','driver','admin')),
    approval_status  NVARCHAR(20)  NOT NULL
        CONSTRAINT DF_users_approval DEFAULT 'approved'
        CONSTRAINT CK_users_approval CHECK (approval_status IN ('pending','approved','rejected')),
    is_active        BIT           NOT NULL CONSTRAINT DF_users_active DEFAULT 1,
    created_at       DATETIME2     NOT NULL CONSTRAINT DF_users_created DEFAULT SYSDATETIME()
);
GO
USE SEARS_DB;
GO

IF OBJECT_ID('dbo.drivers', 'U') IS NULL
CREATE TABLE dbo.drivers (
    driver_id       INT IDENTITY(1,1) PRIMARY KEY,
    user_id         INT NOT NULL UNIQUE
        CONSTRAINT FK_drivers_users REFERENCES dbo.users(user_id),
    license_number  NVARCHAR(50) NOT NULL UNIQUE,
    created_at      DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

IF OBJECT_ID('dbo.ambulances', 'U') IS NULL
CREATE TABLE dbo.ambulances (
    ambulance_id    INT IDENTITY(1,1) PRIMARY KEY,
    plate_number    NVARCHAR(20) NOT NULL UNIQUE,
    model           NVARCHAR(50) NULL,
    driver_id       INT NULL
        CONSTRAINT FK_ambulances_drivers REFERENCES dbo.drivers(driver_id),
    status          NVARCHAR(20) NOT NULL DEFAULT 'available'
        CONSTRAINT CK_ambulances_status CHECK (status IN ('available','busy','offline')),
    current_lat     DECIMAL(9,6) NULL,
    current_lng     DECIMAL(9,6) NULL,
    updated_at      DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

IF OBJECT_ID('dbo.emergencies', 'U') IS NULL
CREATE TABLE dbo.emergencies (
    emergency_id    INT IDENTITY(1,1) PRIMARY KEY,
    citizen_id      INT NOT NULL
        CONSTRAINT FK_emergencies_users REFERENCES dbo.users(user_id),
    emergency_type  NVARCHAR(50) NOT NULL,
    description     NVARCHAR(500) NULL,
    severity        TINYINT NOT NULL
        CONSTRAINT CK_emergencies_severity CHECK (severity BETWEEN 1 AND 5),
    latitude        DECIMAL(9,6) NOT NULL,
    longitude       DECIMAL(9,6) NOT NULL,
    address         NVARCHAR(255) NULL,
    status          NVARCHAR(20) NOT NULL DEFAULT 'pending'
        CONSTRAINT CK_emergencies_status CHECK (status IN
            ('pending','assigned','en_route','arrived','completed','cancelled')),
    created_at      DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

IF OBJECT_ID('dbo.dispatches', 'U') IS NULL
CREATE TABLE dbo.dispatches (
    dispatch_id       INT IDENTITY(1,1) PRIMARY KEY,
    emergency_id      INT NOT NULL
        CONSTRAINT FK_dispatches_emergencies REFERENCES dbo.emergencies(emergency_id),
    ambulance_id      INT NOT NULL
        CONSTRAINT FK_dispatches_ambulances REFERENCES dbo.ambulances(ambulance_id),
    dispatcher_id     INT NULL
        CONSTRAINT FK_dispatches_users REFERENCES dbo.users(user_id),
    route_distance_km DECIMAL(8,2) NULL,
    eta_minutes       INT NULL,
    status            NVARCHAR(20) NOT NULL DEFAULT 'assigned'
        CONSTRAINT CK_dispatches_status CHECK (status IN
            ('assigned','en_route','arrived','completed','cancelled')),
    assigned_at       DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    arrived_at        DATETIME2 NULL
);
GO

IF OBJECT_ID('dbo.location_history', 'U') IS NULL
CREATE TABLE dbo.location_history (
    location_id     BIGINT IDENTITY(1,1) PRIMARY KEY,
    ambulance_id    INT NOT NULL
        CONSTRAINT FK_location_ambulances REFERENCES dbo.ambulances(ambulance_id),
    latitude        DECIMAL(9,6) NOT NULL,
    longitude       DECIMAL(9,6) NOT NULL,
    recorded_at     DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO