-- CreateTable
CREATE TABLE "Role" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "name" TEXT NOT NULL
);

-- CreateTable
CREATE TABLE "Permission" (
    "id" TEXT NOT NULL PRIMARY KEY
);

-- CreateTable
CREATE TABLE "User" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "email" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "passwordHash" TEXT NOT NULL,
    "roleId" TEXT NOT NULL,
    "active" BOOLEAN NOT NULL DEFAULT true,
    "mustChangePassword" BOOLEAN NOT NULL DEFAULT true,
    "verifiedAt" DATETIME,
    "lastLogin" DATETIME,
    "failures" INTEGER NOT NULL DEFAULT 0,
    "lockedUntil" DATETIME,
    CONSTRAINT "User_roleId_fkey" FOREIGN KEY ("roleId") REFERENCES "Role" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "Session" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "userId" TEXT NOT NULL,
    "csrf" TEXT NOT NULL,
    "expiresAt" DATETIME NOT NULL,
    CONSTRAINT "Session_userId_fkey" FOREIGN KEY ("userId") REFERENCES "User" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "AccountToken" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "userId" TEXT NOT NULL,
    "purpose" TEXT NOT NULL,
    "expiresAt" DATETIME NOT NULL,
    CONSTRAINT "AccountToken_userId_fkey" FOREIGN KEY ("userId") REFERENCES "User" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "Branch" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "name" TEXT NOT NULL,
    "active" BOOLEAN NOT NULL DEFAULT true
);

-- CreateTable
CREATE TABLE "ServiceType" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "name" TEXT NOT NULL
);

-- CreateTable
CREATE TABLE "Asset" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "inventory" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "details" JSONB NOT NULL,
    "branchId" TEXT NOT NULL,
    "active" BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT "Asset_branchId_fkey" FOREIGN KEY ("branchId") REFERENCES "Branch" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "FolioCounter" (
    "year" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "value" INTEGER NOT NULL
);

-- CreateTable
CREATE TABLE "ServiceOrder" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "folio" TEXT NOT NULL,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL,
    "serviceDate" TEXT NOT NULL,
    "startTime" TEXT NOT NULL,
    "endTime" TEXT NOT NULL,
    "branchId" TEXT NOT NULL,
    "technicianId" TEXT NOT NULL,
    "typeId" TEXT NOT NULL,
    "assetId" TEXT,
    "requester" TEXT NOT NULL,
    "requesterEmail" TEXT NOT NULL,
    "area" TEXT NOT NULL,
    "ticket" TEXT NOT NULL,
    "ticketId" TEXT NOT NULL,
    "ticketUrl" TEXT NOT NULL,
    "status" TEXT NOT NULL DEFAULT 'BORRADOR',
    "revision" INTEGER NOT NULL DEFAULT 1,
    "details" JSONB NOT NULL,
    CONSTRAINT "ServiceOrder_branchId_fkey" FOREIGN KEY ("branchId") REFERENCES "Branch" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "ServiceOrder_technicianId_fkey" FOREIGN KEY ("technicianId") REFERENCES "User" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "ServiceOrder_typeId_fkey" FOREIGN KEY ("typeId") REFERENCES "ServiceType" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "ServiceOrder_assetId_fkey" FOREIGN KEY ("assetId") REFERENCES "Asset" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "ServiceAction" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "serviceId" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "minutes" INTEGER,
    CONSTRAINT "ServiceAction_serviceId_fkey" FOREIGN KEY ("serviceId") REFERENCES "ServiceOrder" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "ServiceMaterial" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "serviceId" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "quantity" REAL NOT NULL,
    CONSTRAINT "ServiceMaterial_serviceId_fkey" FOREIGN KEY ("serviceId") REFERENCES "ServiceOrder" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "ServiceEvidence" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "serviceId" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "mime" TEXT NOT NULL,
    "path" TEXT NOT NULL,
    "sha256" TEXT NOT NULL,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "ServiceEvidence_serviceId_fkey" FOREIGN KEY ("serviceId") REFERENCES "ServiceOrder" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "SignatureRequest" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "tokenHash" TEXT NOT NULL,
    "serviceId" TEXT NOT NULL,
    "versionId" TEXT NOT NULL,
    "expiresAt" DATETIME NOT NULL,
    "revokedAt" DATETIME,
    "usedAt" DATETIME,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "SignatureRequest_serviceId_fkey" FOREIGN KEY ("serviceId") REFERENCES "ServiceOrder" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "SignatureRequest_versionId_fkey" FOREIGN KEY ("versionId") REFERENCES "DocumentVersion" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "Signature" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "requestId" TEXT NOT NULL,
    "versionId" TEXT NOT NULL,
    "signer" TEXT NOT NULL,
    "acceptance" TEXT NOT NULL,
    "image" BLOB NOT NULL,
    "vectors" JSONB NOT NULL,
    "signedAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "Signature_requestId_fkey" FOREIGN KEY ("requestId") REFERENCES "SignatureRequest" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "Signature_versionId_fkey" FOREIGN KEY ("versionId") REFERENCES "DocumentVersion" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "DocumentVersion" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "serviceId" TEXT NOT NULL,
    "revision" INTEGER NOT NULL,
    "snapshot" JSONB NOT NULL,
    "snapshotHash" TEXT NOT NULL,
    "verificationHash" TEXT NOT NULL,
    "pdfPath" TEXT,
    "pdfHash" TEXT,
    "state" TEXT NOT NULL DEFAULT 'PENDIENTE',
    "error" TEXT,
    "lockedAt" DATETIME,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "DocumentVersion_serviceId_fkey" FOREIGN KEY ("serviceId") REFERENCES "ServiceOrder" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "EmailNotification" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "versionId" TEXT NOT NULL,
    "recipient" TEXT NOT NULL,
    "status" TEXT NOT NULL DEFAULT 'PENDIENTE',
    "attempts" INTEGER NOT NULL DEFAULT 0,
    "nextAttempt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lockedAt" DATETIME,
    "lastAttempt" DATETIME,
    "acceptedAt" DATETIME,
    "messageId" TEXT,
    "error" TEXT,
    "history" JSONB NOT NULL DEFAULT [],
    CONSTRAINT "EmailNotification_versionId_fkey" FOREIGN KEY ("versionId") REFERENCES "DocumentVersion" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "AuditLog" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "actor" TEXT NOT NULL,
    "action" TEXT NOT NULL,
    "entity" TEXT NOT NULL,
    "details" JSONB NOT NULL
);

-- CreateTable
CREATE TABLE "AppSetting" (
    "key" TEXT NOT NULL PRIMARY KEY,
    "value" JSONB NOT NULL
);

-- CreateTable
CREATE TABLE "ZohoIntegration" (
    "id" TEXT NOT NULL PRIMARY KEY DEFAULT 'default',
    "enabled" BOOLEAN NOT NULL DEFAULT false,
    "organizationId" TEXT,
    "configuration" JSONB NOT NULL
);

-- CreateTable
CREATE TABLE "_PermissionToRole" (
    "A" TEXT NOT NULL,
    "B" TEXT NOT NULL,
    CONSTRAINT "_PermissionToRole_A_fkey" FOREIGN KEY ("A") REFERENCES "Permission" ("id") ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT "_PermissionToRole_B_fkey" FOREIGN KEY ("B") REFERENCES "Role" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateIndex
CREATE UNIQUE INDEX "User_email_key" ON "User"("email");

-- CreateIndex
CREATE INDEX "Session_expiresAt_idx" ON "Session"("expiresAt");

-- CreateIndex
CREATE UNIQUE INDEX "Branch_name_key" ON "Branch"("name");

-- CreateIndex
CREATE UNIQUE INDEX "Asset_inventory_key" ON "Asset"("inventory");

-- CreateIndex
CREATE UNIQUE INDEX "ServiceOrder_folio_key" ON "ServiceOrder"("folio");

-- CreateIndex
CREATE INDEX "ServiceOrder_technicianId_createdAt_idx" ON "ServiceOrder"("technicianId", "createdAt");

-- CreateIndex
CREATE INDEX "ServiceOrder_branchId_status_idx" ON "ServiceOrder"("branchId", "status");

-- CreateIndex
CREATE INDEX "ServiceOrder_ticket_idx" ON "ServiceOrder"("ticket");

-- CreateIndex
CREATE UNIQUE INDEX "ServiceEvidence_path_key" ON "ServiceEvidence"("path");

-- CreateIndex
CREATE UNIQUE INDEX "SignatureRequest_tokenHash_key" ON "SignatureRequest"("tokenHash");

-- CreateIndex
CREATE INDEX "SignatureRequest_serviceId_idx" ON "SignatureRequest"("serviceId");

-- CreateIndex
CREATE UNIQUE INDEX "Signature_requestId_key" ON "Signature"("requestId");

-- CreateIndex
CREATE UNIQUE INDEX "Signature_versionId_key" ON "Signature"("versionId");

-- CreateIndex
CREATE UNIQUE INDEX "DocumentVersion_verificationHash_key" ON "DocumentVersion"("verificationHash");

-- CreateIndex
CREATE UNIQUE INDEX "DocumentVersion_pdfPath_key" ON "DocumentVersion"("pdfPath");

-- CreateIndex
CREATE UNIQUE INDEX "DocumentVersion_serviceId_revision_key" ON "DocumentVersion"("serviceId", "revision");

-- CreateIndex
CREATE INDEX "EmailNotification_status_nextAttempt_idx" ON "EmailNotification"("status", "nextAttempt");

-- CreateIndex
CREATE UNIQUE INDEX "EmailNotification_versionId_recipient_key" ON "EmailNotification"("versionId", "recipient");

-- CreateIndex
CREATE INDEX "AuditLog_at_idx" ON "AuditLog"("at");

-- CreateIndex
CREATE UNIQUE INDEX "_PermissionToRole_AB_unique" ON "_PermissionToRole"("A", "B");

-- CreateIndex
CREATE INDEX "_PermissionToRole_B_index" ON "_PermissionToRole"("B");


CREATE TRIGGER immutable_signature_update BEFORE UPDATE ON Signature BEGIN SELECT RAISE(ABORT,'Las firmas son inmutables'); END;
CREATE TRIGGER immutable_signature_delete BEFORE DELETE ON Signature BEGIN SELECT RAISE(ABORT,'Las firmas son inmutables'); END;
CREATE TRIGGER immutable_audit_update BEFORE UPDATE ON AuditLog BEGIN SELECT RAISE(ABORT,'La auditoría es inmutable'); END;
CREATE TRIGGER immutable_audit_delete BEFORE DELETE ON AuditLog BEGIN SELECT RAISE(ABORT,'La auditoría es inmutable'); END;
CREATE TRIGGER immutable_version_delete BEFORE DELETE ON DocumentVersion BEGIN SELECT RAISE(ABORT,'Las versiones no se eliminan'); END;
CREATE TRIGGER immutable_version_update BEFORE UPDATE ON DocumentVersion
WHEN NEW.snapshot IS NOT OLD.snapshot OR NEW.snapshotHash IS NOT OLD.snapshotHash OR NEW.revision IS NOT OLD.revision OR NEW.serviceId IS NOT OLD.serviceId OR NEW.verificationHash IS NOT OLD.verificationHash OR (OLD.pdfPath IS NOT NULL AND (NEW.pdfPath IS NOT OLD.pdfPath OR NEW.pdfHash IS NOT OLD.pdfHash))
BEGIN SELECT RAISE(ABORT,'La versión y el PDF definitivo son inmutables'); END;
