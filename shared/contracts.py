from enum import Enum

from pydantic import BaseModel, Field


class Status(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    NEEDS_HUMAN = "needs_human"


class TaskRequest(BaseModel):
    """Ce que l'orchestrateur envoie à un agent."""
    issue_number: int
    repo: str
    title: str
    objective: str
    acceptance_criteria: list[str] = Field(default_factory=list)
    branch: str | None = None
    previous_feedback: str | None = None


class FileChange(BaseModel):
    path: str
    action: str  # "create", "modify" ou "delete"


class CodeChangeResult(BaseModel):
    """Ce que l'agent Dev renvoie."""
    status: Status
    branch: str
    summary: str
    files_changed: list[FileChange] = Field(default_factory=list)
    diagnostics_remaining: int = 0


class FailedTest(BaseModel):
    test_name: str
    message: str


class TestRunReport(BaseModel):
    """Ce que l'agent Test renvoie."""
    status: Status
    passed: int = 0
    failed: int = 0
    lint_errors: int = 0
    failures: list[FailedTest] = Field(default_factory=list)
    summary: str = ""


class DeploymentReport(BaseModel):
    """Ce que l'agent Déploiement renvoie."""
    status: Status
    environment: str  # "staging" ou "production"
    smoke_tests_passed: bool = False
    url: str | None = None
    requires_approval: bool = False
    summary: str = ""
  

class VerifyRequest(BaseModel):
    """Ce que l'orchestrateur envoie à l'agent Test."""
    issue_number: int
    branch: str  