CREATE FUNCTION protect_signature() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Las firmas son inmutables'; END;
$$;
CREATE TRIGGER immutable_signature BEFORE UPDATE OR DELETE ON "Signature" FOR EACH ROW EXECUTE FUNCTION protect_signature();
CREATE FUNCTION protect_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Los registros de auditoría son inmutables'; END;
$$;
CREATE TRIGGER immutable_audit BEFORE UPDATE OR DELETE ON "AuditLog" FOR EACH ROW EXECUTE FUNCTION protect_audit();
CREATE FUNCTION protect_version() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Las versiones no se eliminan'; END IF;
 IF NEW."snapshot" IS DISTINCT FROM OLD."snapshot" OR NEW."snapshotHash" IS DISTINCT FROM OLD."snapshotHash" OR NEW."revision" IS DISTINCT FROM OLD."revision" OR NEW."serviceId" IS DISTINCT FROM OLD."serviceId" OR NEW."verificationHash" IS DISTINCT FROM OLD."verificationHash" THEN RAISE EXCEPTION 'El contenido de una versión es inmutable'; END IF;
 IF OLD."pdfPath" IS NOT NULL AND (NEW."pdfPath" IS DISTINCT FROM OLD."pdfPath" OR NEW."pdfHash" IS DISTINCT FROM OLD."pdfHash") THEN RAISE EXCEPTION 'Un PDF definitivo no se reemplaza'; END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER immutable_version BEFORE UPDATE OR DELETE ON "DocumentVersion" FOR EACH ROW EXECUTE FUNCTION protect_version();
