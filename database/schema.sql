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