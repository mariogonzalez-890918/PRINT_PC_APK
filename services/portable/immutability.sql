CREATE TRIGGER immutable_signature_update BEFORE UPDATE ON Signature BEGIN SELECT RAISE(ABORT,'Las firmas son inmutables'); END;
CREATE TRIGGER immutable_signature_delete BEFORE DELETE ON Signature BEGIN SELECT RAISE(ABORT,'Las firmas son inmutables'); END;
CREATE TRIGGER immutable_audit_update BEFORE UPDATE ON AuditLog BEGIN SELECT RAISE(ABORT,'La auditoría es inmutable'); END;
CREATE TRIGGER immutable_audit_delete BEFORE DELETE ON AuditLog BEGIN SELECT RAISE(ABORT,'La auditoría es inmutable'); END;
CREATE TRIGGER immutable_version_delete BEFORE DELETE ON DocumentVersion BEGIN SELECT RAISE(ABORT,'Las versiones no se eliminan'); END;
CREATE TRIGGER immutable_version_update BEFORE UPDATE ON DocumentVersion
WHEN NEW.snapshot IS NOT OLD.snapshot OR NEW.snapshotHash IS NOT OLD.snapshotHash OR NEW.revision IS NOT OLD.revision OR NEW.serviceId IS NOT OLD.serviceId OR NEW.verificationHash IS NOT OLD.verificationHash OR (OLD.pdfPath IS NOT NULL AND (NEW.pdfPath IS NOT OLD.pdfPath OR NEW.pdfHash IS NOT OLD.pdfHash))
BEGIN SELECT RAISE(ABORT,'La versión y el PDF definitivo son inmutables'); END;
