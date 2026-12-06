import type { UserRole } from "./types";

export function canFinalizeFinding(role: UserRole): boolean {
  return role === "reviewing_officer" || role === "admin";
}

export function canResolveDisambiguation(role: UserRole): boolean {
  return role === "reviewing_officer" || role === "admin";
}

export function canOverrideAuthority(role: UserRole): boolean {
  return role === "reviewing_officer" || role === "admin";
}

export function canUploadOrAudit(role: UserRole): boolean {
  return role === "reviewer" || role === "reviewing_officer" || role === "admin";
}

export function canDeleteProject(role: UserRole): boolean {
  return role === "reviewing_officer" || role === "admin";
}
