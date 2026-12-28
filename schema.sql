CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(50) NOT NULL UNIQUE
        CONSTRAINT users_email_lowercase CHECK (email = lower(email)),
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS items (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    type VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    date DATE NOT NULL,
    end_date DATE,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL
        CHECK (category IN ('Bags', 'Clothing', 'Electronics', 'Keys',
                            'Jewelry', 'Accessories', 'Sports', 'Documents', 'Other')),
    colors VARCHAR(20)[] NOT NULL CHECK (cardinality(colors) > 0),
    brand VARCHAR(100),
    location TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    returned_at TIMESTAMPTZ,
    -- A returned item always carries its return date, and nothing else does.
    deleted_at TIMESTAMPTZ,
    CONSTRAINT items_returned_at_matches_status
        CHECK ((status = 'returned') = (returned_at IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS item_photos (
    id BIGSERIAL PRIMARY KEY,
    item_id BIGINT NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    image_data BYTEA NOT NULL,
    content_type VARCHAR(50) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT item_photos_one_per_item UNIQUE (item_id)
);

CREATE TABLE IF NOT EXISTS conversations (
    id BIGSERIAL PRIMARY KEY,
    item_id BIGINT NOT NULL REFERENCES items(id),
    founder_id INTEGER NOT NULL REFERENCES users(id),
    claimant_id INTEGER NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT conversations_unique_pair UNIQUE (item_id, founder_id, claimant_id),
    CONSTRAINT conversations_two_people CHECK (founder_id <> claimant_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id BIGSERIAL PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id),
    content TEXT NOT NULL CHECK (length(content) > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS messages_conversation_created_idx
    ON messages (conversation_id, created_at);