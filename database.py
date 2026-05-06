import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config
from models import JobPostingModel

class DatabaseManager:
    def __init__(self):
        self.conn_params = {
            "host": Config.DB_HOST,
            "port": Config.DB_PORT,
            "database": Config.DB_NAME,
            "user": Config.DB_USER,
            "password": Config.DB_PASSWORD,
            "sslmode": Config.DB_SSL,
        }

    def test_connection(self) -> bool:
        """Tests the database connection."""
        try:
            with psycopg2.connect(**self.conn_params) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
            print("[OK] PostgreSQL connection successful!")
            return True
        except Exception as e:
            print(f"[ERROR] PostgreSQL connection failed: {e}")
            return False

    def list_tables(self) -> list:
        """Lists all tables in the database (for debugging)."""
        query = """
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
        """
        try:
            with psycopg2.connect(**self.conn_params) as conn:
                with conn.cursor() as cur:
                    cur.execute(query)
                    tables = [row[0] for row in cur.fetchall()]
                    print(f"[INFO] Tables found: {tables}")
                    return tables
        except Exception as e:
            print(f"[ERROR] Could not list tables: {e}")
            return []

    def fetch_job_postings(self) -> list:
        """
        Fetch all active job postings with their skills from PostgreSQL.
        Uses confirmed table names: "JobPostings" and "JobPostingSkills".
        """
        query = """
        SELECT 
            j.id::text AS id,
            j.title,
            j.description,
            j.job_type,
            j.work_type,
            j.experience_level,
            j.salary_min,
            j.salary_max,
            COALESCE(
                ARRAY_AGG(s.name) FILTER (WHERE s.name IS NOT NULL AND s.name != ''),
                ARRAY[]::text[]
            ) AS skills
        FROM "JobPostings" j
        LEFT JOIN "JobPostingSkills" s ON j.id = s."JobPostingId"
        WHERE j."IsActive" = true
        GROUP BY j.id, j.title, j.description, j.job_type, j.work_type, 
                 j.experience_level, j.salary_min, j.salary_max
        ORDER BY j.title;
        """
        try:
            with psycopg2.connect(**self.conn_params) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(query)
                    rows = cur.fetchall()
                    jobs = []
                    for row in rows:
                        job = JobPostingModel(
                            id=str(row["id"]),
                            title=row["title"],
                            description=row["description"] or "",
                            job_type=row["job_type"] or 1,
                            work_type=row["work_type"] or 1,
                            experience_level=row["experience_level"] or 2,
                            salary_min=float(row["salary_min"]) if row["salary_min"] else None,
                            salary_max=float(row["salary_max"]) if row["salary_max"] else None,
                            skills=list(row["skills"]) if row["skills"] else []
                        )
                        jobs.append(job)
                    print(f"[OK] Fetched {len(jobs)} active job postings from PostgreSQL.")
                    return jobs
        except Exception as e:
            print(f"[ERROR] Query failed: {e}")
            # Try with lowercase column names if EF Core used snake_case
            return self._fetch_snake_case()

    def _fetch_snake_case(self) -> list:
        """Fallback: try snake_case column names."""
        query = """
        SELECT 
            j.id::text AS id,
            j.title,
            j.description,
            j.job_type,
            j.work_type,
            j.experience_level,
            j.salary_min,
            j.salary_max,
            COALESCE(
                ARRAY_AGG(s.name) FILTER (WHERE s.name IS NOT NULL AND s.name != ''),
                ARRAY[]::text[]
            ) AS skills
        FROM "JobPostings" j
        LEFT JOIN "JobPostingSkills" s ON j.id = s.job_posting_id
        WHERE j.is_active = true
        GROUP BY j.id, j.title, j.description, j.job_type, j.work_type, 
                 j.experience_level, j.salary_min, j.salary_max
        ORDER BY j.title;
        """
        try:
            with psycopg2.connect(**self.conn_params) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(query)
                    rows = cur.fetchall()
                    jobs = []
                    for row in rows:
                        job = JobPostingModel(
                            id=str(row["id"]),
                            title=row["title"],
                            description=row["description"] or "",
                            job_type=row["job_type"] or 1,
                            work_type=row["work_type"] or 1,
                            experience_level=row["experience_level"] or 2,
                            salary_min=float(row["salary_min"]) if row["salary_min"] else None,
                            salary_max=float(row["salary_max"]) if row["salary_max"] else None,
                            skills=list(row["skills"]) if row["skills"] else []
                        )
                        jobs.append(job)
                    print(f"[OK] Fetched {len(jobs)} active job postings (snake_case fallback).")
                    return jobs
        except Exception as e:
            print(f"[ERROR] Fallback query also failed: {e}")
            return []
