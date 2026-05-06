from dataclasses import dataclass, field
from typing import Optional


class JobType:
    FULL_TIME = 1
    PART_TIME = 2
    INTERNSHIP = 3

    _labels = {1: "Full Time", 2: "Part Time", 3: "Internship"}

    @classmethod
    def label(cls, value: int) -> str:
        return cls._labels.get(value, "Unknown")


class WorkMode:
    ON_SITE = 1
    REMOTE = 2
    HYBRID = 3

    _labels = {1: "On Site", 2: "Remote", 3: "Hybrid"}

    @classmethod
    def label(cls, value: int) -> str:
        return cls._labels.get(value, "Unknown")


class ExperienceLevel:
    INTERNSHIP = 1
    JUNIOR = 2
    MID = 3
    SENIOR = 4
    LEAD = 5
    MANAGER = 6
    DIRECTOR = 7
    EXECUTIVE = 8

    _labels = {
        1: "Internship", 2: "Junior", 3: "Mid", 4: "Senior",
        5: "Lead", 6: "Manager", 7: "Director", 8: "Executive",
    }

    @classmethod
    def label(cls, value: int) -> str:
        return cls._labels.get(value, "Unknown")


@dataclass
class JobPosting:
    """Core domain entity. No framework dependencies."""
    id: str
    title: str
    description: str
    job_type: int
    work_type: int
    experience_level: int
    salary_min: Optional[float]
    salary_max: Optional[float]
    skills: list[str] = field(default_factory=list)

    # --- Computed properties ---
    @property
    def job_type_label(self) -> str:
        return JobType.label(self.job_type)

    @property
    def work_type_label(self) -> str:
        return WorkMode.label(self.work_type)

    @property
    def experience_label(self) -> str:
        return ExperienceLevel.label(self.experience_level)

    @property
    def salary_range(self) -> str:
        if self.salary_min and self.salary_max:
            return f"${self.salary_min:,.0f} - ${self.salary_max:,.0f}"
        if self.salary_min:
            return f"${self.salary_min:,.0f}+"
        return "Not specified"

    @property
    def clean_skills(self) -> list[str]:
        return [s.strip() for s in self.skills if s and s.strip()]

    def to_embedding_text(self) -> str:
        """Produces the rich text block that will be embedded into ChromaDB."""
        skills_text = ", ".join(self.clean_skills) if self.clean_skills else "Not specified"
        return (
            f"Job Title: {self.title}\n"
            f"Description: {self.description}\n"
            f"Experience Level: {self.experience_label}\n"
            f"Job Type: {self.job_type_label}\n"
            f"Work Mode: {self.work_type_label}\n"
            f"Required Skills: {skills_text}\n"
            f"Salary: {self.salary_range}"
        )

    def to_metadata(self) -> dict:
        """Flat dict for ChromaDB metadata (strings only)."""
        return {
            "id": self.id,
            "title": self.title,
            "experience_level": self.experience_label,
            "job_type": self.job_type_label,
            "work_type": self.work_type_label,
            "salary": self.salary_range,
            "skills": ", ".join(self.clean_skills),
        }
