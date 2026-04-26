-- Procedure to add phone to existing contact
CREATE OR REPLACE PROCEDURE add_phone(
    p_contact_name VARCHAR,
    p_phone VARCHAR,
    p_type VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_contact_id INTEGER;
BEGIN
    -- Get contact ID
    SELECT id INTO v_contact_id 
    FROM contacts 
    WHERE name = p_contact_name;
    
    IF v_contact_id IS NULL THEN
        RAISE EXCEPTION 'Contact "%" not found', p_contact_name;
    END IF;
    
    -- Insert phone number
    INSERT INTO phones (contact_id, phone, type)
    VALUES (v_contact_id, p_phone, p_type)
    ON CONFLICT (contact_id, phone) DO NOTHING;
    
    IF NOT FOUND THEN
        RAISE NOTICE 'Phone number % already exists for contact %', p_phone, p_contact_name;
    END IF;
END;
$$;

-- Procedure to move contact to group (creates group if not exists)
CREATE OR REPLACE PROCEDURE move_to_group(
    p_contact_name VARCHAR,
    p_group_name VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_group_id INTEGER;
    v_contact_id INTEGER;
BEGIN
    -- Get or create group
    SELECT id INTO v_group_id FROM groups WHERE name = p_group_name;
    
    IF v_group_id IS NULL THEN
        INSERT INTO groups (name) VALUES (p_group_name)
        RETURNING id INTO v_group_id;
        RAISE NOTICE 'Created new group: %', p_group_name;
    END IF;
    
    -- Get contact ID
    SELECT id INTO v_contact_id 
    FROM contacts 
    WHERE name = p_contact_name;
    
    IF v_contact_id IS NULL THEN
        RAISE EXCEPTION 'Contact "%" not found', p_contact_name;
    END IF;
    
    -- Update contact's group
    UPDATE contacts SET group_id = v_group_id WHERE id = v_contact_id;
    RAISE NOTICE 'Contact % moved to group %', p_contact_name, p_group_name;
END;
$$;

-- Function to search contacts across all fields
CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
RETURNS TABLE(
    contact_name VARCHAR,
    contact_email VARCHAR,
    contact_birthday DATE,
    group_name VARCHAR,
    phones TEXT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT DISTINCT
        c.name::VARCHAR,
        c.email::VARCHAR,
        c.birthday::DATE,
        g.name::VARCHAR,
        STRING_AGG(DISTINCT p.phone || ' (' || p.type || ')', ', ' ORDER BY p.phone)::TEXT as phones
    FROM contacts c
    LEFT JOIN groups g ON c.group_id = g.id
    LEFT JOIN phones p ON c.id = p.contact_id
    WHERE 
        c.name ILIKE '%' || p_query || '%'
        OR c.email ILIKE '%' || p_query || '%'
        OR p.phone ILIKE '%' || p_query || '%'
    GROUP BY c.id, c.name, c.email, c.birthday, g.name
    ORDER BY c.name;
END;
$$;

-- Paginated query function
CREATE OR REPLACE FUNCTION get_contacts_paginated(
    p_limit INTEGER,
    p_offset INTEGER,
    p_sort_by VARCHAR DEFAULT 'name'
)
RETURNS TABLE(
    contact_name VARCHAR,
    contact_email VARCHAR,
    contact_birthday DATE,
    group_name VARCHAR,
    phones TEXT,
    total_count BIGINT
)
LANGUAGE plpgsql
AS $$
BEGIN
    -- Get total count
    SELECT COUNT(*) INTO total_count FROM contacts;
    
    -- Return paginated results
    RETURN QUERY EXECUTE format('
        SELECT 
            c.name::VARCHAR,
            c.email::VARCHAR,
            c.birthday::DATE,
            g.name::VARCHAR,
            COALESCE(STRING_AGG(DISTINCT p.phone || '' ('' || p.type || '')'', '', '' ORDER BY p.phone), '''')::TEXT as phones
        FROM contacts c
        LEFT JOIN groups g ON c.group_id = g.id
        LEFT JOIN phones p ON c.id = p.contact_id
        GROUP BY c.id, c.name, c.email, c.birthday, g.name
        ORDER BY %I %s
        LIMIT %s OFFSET %s',
        p_sort_by,
        CASE WHEN p_sort_by = 'name' THEN 'ASC' ELSE 'ASC' END,
        p_limit,
        p_offset
    );
END;
$$;