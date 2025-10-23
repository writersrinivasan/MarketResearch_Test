-- Initialize database schema for Market Research AI Backend

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for performance
-- Additional indexes will be created by SQLAlchemy based on model definitions

-- Create stored procedure for cleanup (optional)
CREATE OR REPLACE FUNCTION cleanup_old_queries()
RETURNS void AS $$
BEGIN
    -- Delete queries older than 1 year
    DELETE FROM research_queries 
    WHERE created_at < NOW() - INTERVAL '1 year' 
    AND status = 'completed';
    
    -- Delete old audit logs (keep 3 years)
    DELETE FROM audit_logs 
    WHERE created_at < NOW() - INTERVAL '3 years';
END;
$$ LANGUAGE plpgsql;

-- Create function to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
