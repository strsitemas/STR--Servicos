import { neon } from "@neondatabase/serverless";

const PROJETO = "jolly-bread-07744005";
const BRANCH = "br-late-glitter-b60qopbx";
const HOST =
  "ep-shiny-glade-b6bdf08p.c-2.sa-east-1.aws.neon.tech";

export function bancoWizard() {
  if (
    process.env.VERCEL_ENV !== "preview" ||
    process.env.NEON_BRANCH !== "homologacao" ||
    process.env.NEON_BRANCH_ID !== BRANCH ||
    process.env.NEON_PROJECT_ID !== PROJETO
  ) {
    return null;
  }

  const connectionString =
    process.env.DATABASE_URL_UNPOOLED;

  if (!connectionString) return null;

  try {
    const url = new URL(connectionString);

    if (
      url.protocol !== "postgresql:" &&
      url.protocol !== "postgres:"
    ) return null;

    if (
      url.hostname !== HOST ||
      url.port && url.port !== "5432" ||
      url.username !== "neondb_owner" ||
      url.pathname !== "/neondb" ||
      !url.password ||
      url.searchParams.get("sslmode") !== "require"
    ) return null;

    return neon(connectionString);
  } catch {
    return null;
  }
}
