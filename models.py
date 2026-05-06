from dataclasses import dataclass, field
from typing import Optional, List

@dataclass
class JobPostingModel:
    id: str
    title: str
    description: str
    job_type: int
    work_type: int
    experience_level: int
    salary_min: Optional[float]
    salary_max: Optional[float]
    skills: List[str] = field(default_factory=list)

    @property
    def job_type_str(self) -> str:
        return {1: "Full Time", 2: "Part Time", 3: "Internship"}.get(self.job_type, "Unknown")

    @property
    def work_type_str(self) -> str:
        return {1: "On Site", 2: "Remote", 3: "Hybrid"}.get(self.work_type, "Unknown")

    @property
    def experience_level_str(self) -> str:
        return {
            1: "Internship", 2: "Junior", 3: "Mid", 4: "Senior",
            5: "Lead", 6: "Manager", 7: "Director", 8: "Executive"
        }.get(self.experience_level, "Unknown")

    @property
    def salary_str(self) -> str:
        if self.salary_min and self.salary_max:
            return f"${self.salary_min:,.0f} - ${self.salary_max:,.0f}"
        elif self.salary_min:
            return f"${self.salary_min:,.0f}+"
        return "Not specified"

    def to_document_text(self) -> str:
        """Creates a rich text document for embedding."""
        skills_text = ", ".join([s for s in self.skills if s]) if self.skills else "Not specified"
        return (
            f"Job Title: {self.title}\n"
            f"Description: {self.description}\n"
            f"Experience Level: {self.experience_level_str}\n"
            f"Job Type: {self.job_type_str}\n"
            f"Work Mode: {self.work_type_str}\n"
            f"Required Skills: {skills_text}\n"
            f"Salary: {self.salary_str}"
        )

    def to_metadata(self) -> dict:
        """Returns metadata for ChromaDB storage."""
        return {
            "id": self.id,
            "title": self.title,
            "experience_level": self.experience_level_str,
            "job_type": self.job_type_str,
            "work_type": self.work_type_str,
            "salary": self.salary_str,
            "skills": ", ".join([s for s in self.skills if s]),
        }
