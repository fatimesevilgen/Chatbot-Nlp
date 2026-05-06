import psycopg2
from psycopg2.extras import RealDictCursor

from app.core.config import DatabaseConfig
from app.domain.job_posting import JobPosting
from app.services.interfaces import IJobRepository


class PostgresJobRepository(IJobRepository):
    """
    Fetches job postings from PostgreSQL.
    Implements IJobRepository (Dependency Inversion Principle).
    """

    _QUERY = """
        SELECT
            j."Id"::text               AS id,
            j."Title"                  AS title,
            j."Description"            AS description,
            j."JobType"                AS job_type,
            j."WorkType"               AS work_type,
            j."ExperienceLevel"        AS experience_level,
            j."SalaryMin"              AS salary_min,
            j."SalaryMax"              AS salary_max,
            COALESCE(
                ARRAY_AGG(s."Name") FILTER (WHERE s."Name" IS NOT NULL AND s."Name" <> ''),
                ARRAY[]::text[]
            ) AS skills
        FROM "JobPostings" j
        LEFT JOIN "JobPostingSkills" s ON j."Id" = s."JobPostingId"
        WHERE j."IsActive" = true
        GROUP BY j."Id", j."Title", j."Description", j."JobType",
                 j."WorkType", j."ExperienceLevel", j."SalaryMin", j."SalaryMax"
        ORDER BY j."Title";
    """

    # Fallback for snake_case columns (if EF Core uses different convention)
    _QUERY_SNAKE = """
        SELECT
            j.id::text                 AS id,
            j.title,
            j.description,
            j.job_type,
            j.work_type,
            j.experience_level,
            j.salary_min,
            j.salary_max,
            COALESCE(
                ARRAY_AGG(s.name) FILTER (WHERE s.name IS NOT NULL AND s.name <> ''),
                ARRAY[]::text[]
            ) AS skills
        FROM "JobPostings" j
        LEFT JOIN "JobPostingSkills" s ON j.id = s.job_posting_id
        WHERE j.is_active = true
        GROUP BY j.id, j.title, j.description, j.job_type,
                 j.work_type, j.experience_level, j.salary_min, j.salary_max
        ORDER BY j.title;
    """

    def __init__(self, db_config: DatabaseConfig) -> None:
        self._conn_params = db_config.psycopg2_params

    def get_active_jobs(self) -> list[JobPosting]:
        """Returns all active job postings. Tries PascalCase first, falls back to snake_case."""
        for query in (self._QUERY, self._QUERY_SNAKE):
            try:
                jobs = self._execute(query)
                print(f"[DB] Fetched {len(jobs)} active job postings.")
                return jobs
            except psycopg2.errors.UndefinedColumn:
                print("[DB] Column name mismatch, trying fallback query...")
                continue
            except Exception as exc:
                print(f"[DB] Query error: {exc}")
                return []
        print("[DB] All query variants failed.")
        return []

    def _execute(self, query: str) -> list[JobPosting]:
        with psycopg2.connect(**self._conn_params) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query)
                return [self._map(row) for row in cur.fetchall()]

    @staticmethod
    def _map(row: dict) -> JobPosting:
        return JobPosting(
            id=str(row["id"]),
            title=row["title"] or "",
            description=row["description"] or "",
            job_type=int(row["job_type"] or 1),
            work_type=int(row["work_type"] or 1),
            experience_level=int(row["experience_level"] or 2),
            salary_min=float(row["salary_min"]) if row["salary_min"] else None,
            salary_max=float(row["salary_max"]) if row["salary_max"] else None,
            skills=list(row["skills"]) if row["skills"] else [],
        )
