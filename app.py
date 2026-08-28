from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    Session,
)

from pydantic import BaseModel


# ============================================================
# CONFIGURATION
# ============================================================

DATABASE_URL = "sqlite:///./report_hub.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# ============================================================
# DATABASE MODELS
# ============================================================

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    aspice_version = Column(String(20), default="4.0")
    target_capability = Column(Integer, default=2)
    status = Column(String(50), default="Active")
    created_at = Column(DateTime, default=datetime.utcnow)


class Release(Base):
    __tablename__ = "releases"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    version = Column(String(50))
    status = Column(String(50))
    release_date = Column(DateTime)


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    title = Column(String(500))
    description = Column(Text)

    requirement_type = Column(String(50))
    level = Column(String(50))
    priority = Column(String(30))
    status = Column(String(50))

    version = Column(Integer, default=1)
    source_system = Column(String(50))


class ArchitectureElement(Base):
    __tablename__ = "architecture_elements"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    name = Column(String(255))
    element_type = Column(String(100))
    description = Column(Text)


class SoftwareUnit(Base):
    __tablename__ = "software_units"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    name = Column(String(255))
    language = Column(String(50))
    status = Column(String(50))


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    name = Column(String(255))

    test_level = Column(String(50))
    test_type = Column(String(50))

    automated = Column(Boolean, default=False)
    status = Column(String(50))


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(Integer, primary_key=True)

    test_case_id = Column(
        Integer,
        ForeignKey("test_cases.id")
    )

    release_id = Column(
        Integer,
        ForeignKey("releases.id")
    )

    result = Column(String(30))
    executed_at = Column(
        DateTime,
        default=datetime.utcnow
    )


class Problem(Base):
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    title = Column(String(500))
    description = Column(Text)

    severity = Column(String(30))
    priority = Column(String(30))
    status = Column(String(50))

    root_cause = Column(Text)
    resolution = Column(Text)


class ChangeRequest(Base):
    __tablename__ = "change_requests"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))

    external_id = Column(String(100))
    title = Column(String(500))
    reason = Column(Text)

    priority = Column(String(30))
    status = Column(String(50))


class TraceLink(Base):
    __tablename__ = "trace_links"

    id = Column(Integer, primary_key=True)

    source_type = Column(String(50))
    source_id = Column(Integer)

    target_type = Column(String(50))
    target_id = Column(Integer)

    relation_type = Column(String(50))


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id")
    )

    title = Column(String(500))
    evidence_type = Column(String(100))

    source_type = Column(String(50))
    source_id = Column(Integer)

    status = Column(String(50), default="Valid")
    uri = Column(Text)


class AspiceProcess(Base):
    __tablename__ = "aspice_processes"

    id = Column(Integer, primary_key=True)

    code = Column(String(30), unique=True)
    name = Column(String(255))
    process_group = Column(String(100))

    description = Column(Text)


class AspicePractice(Base):
    __tablename__ = "aspice_practices"

    id = Column(Integer, primary_key=True)

    process_id = Column(
        Integer,
        ForeignKey("aspice_processes.id")
    )

    code = Column(String(50))
    description = Column(Text)

    capability_level = Column(Integer, default=1)


class PracticeEvidence(Base):
    __tablename__ = "practice_evidence"

    id = Column(Integer, primary_key=True)

    practice_id = Column(
        Integer,
        ForeignKey("aspice_practices.id")
    )

    evidence_id = Column(
        Integer,
        ForeignKey("evidence.id")
    )

    score = Column(Float, default=0)


class Gap(Base):
    __tablename__ = "gaps"

    id = Column(Integer, primary_key=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id")
    )

    process_code = Column(String(30))

    title = Column(String(500))
    description = Column(Text)

    severity = Column(String(30))
    status = Column(String(50), default="OPEN")

    recommendation = Column(Text)


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id")
    )

    title = Column(String(500))

    severity = Column(String(30))
    probability = Column(Integer)
    impact = Column(Integer)

    status = Column(String(50), default="OPEN")


# ============================================================
# CREATE DATABASE
# ============================================================

Base.metadata.create_all(bind=engine)


# ============================================================
# DATABASE DEPENDENCY
# ============================================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="REPORT HUB",
    description="""
    ALM + PLM + ASPICE + V-Model Engineering Intelligence Platform
    """,
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# PYDANTIC SCHEMAS
# ============================================================

class ProjectCreate(BaseModel):

    code: str
    name: str

    aspice_version: str = "4.0"

    target_capability: int = 2


class RequirementCreate(BaseModel):

    project_id: int

    external_id: str
    title: str

    description: str = ""

    requirement_type: str = "Functional"

    level: str = "System"

    priority: str = "Medium"

    status: str = "Approved"

    source_system: str = "REPORT_HUB"


class TraceCreate(BaseModel):

    source_type: str
    source_id: int

    target_type: str
    target_id: int

    relation_type: str = "traces_to"


class EvidenceCreate(BaseModel):

    project_id: int

    title: str

    evidence_type: str

    source_type: str = ""

    source_id: Optional[int] = None

    uri: str = ""


class ChangeCreate(BaseModel):

    project_id: int

    external_id: str

    title: str

    reason: str

    priority: str = "Medium"


# ============================================================
# ASPICE DATA
# ============================================================

ASPICE_PROCESSES = [

    (
        "SYS.1",
        "Stakeholder Requirements Elicitation",
        "System Engineering"
    ),

    (
        "SYS.2",
        "System Requirements Analysis",
        "System Engineering"
    ),

    (
        "SYS.3",
        "System Architectural Design",
        "System Engineering"
    ),

    (
        "SYS.4",
        "System Integration and Integration Verification",
        "System Engineering"
    ),

    (
        "SYS.5",
        "System Qualification Testing",
        "System Engineering"
    ),

    (
        "SWE.1",
        "Software Requirements Analysis",
        "Software Engineering"
    ),

    (
        "SWE.2",
        "Software Architectural Design",
        "Software Engineering"
    ),

    (
        "SWE.3",
        "Software Detailed Design and Unit Construction",
        "Software Engineering"
    ),

    (
        "SWE.4",
        "Software Unit Verification",
        "Software Engineering"
    ),

    (
        "SWE.5",
        "Software Component Verification and Integration Verification",
        "Software Engineering"
    ),

    (
        "SWE.6",
        "Software Verification",
        "Software Engineering"
    ),

    (
        "HWE.1",
        "Hardware Requirements Analysis",
        "Hardware Engineering"
    ),

    (
        "HWE.2",
        "Hardware Detailed Design",
        "Hardware Engineering"
    ),

    (
        "HWE.3",
        "Hardware Verification",
        "Hardware Engineering"
    ),

    (
        "HWE.4",
        "Hardware Integration and Integration Verification",
        "Hardware Engineering"
    ),

    (
        "VAL.1",
        "Validation",
        "Validation"
    ),

    (
        "SUP.1",
        "Quality Assurance",
        "Supporting"
    ),

    (
        "SUP.8",
        "Configuration Management",
        "Supporting"
    ),

    (
        "SUP.9",
        "Problem Resolution Management",
        "Supporting"
    ),

    (
        "SUP.10",
        "Change Request Management",
        "Supporting"
    ),
]


# ============================================================
# V-MODEL MAPPING
# ============================================================

VMODEL_MAPPING = {

    "SYS.1": {
        "phase": "Stakeholder Requirements",
        "verification": "VAL.1"
    },

    "SYS.2": {
        "phase": "System Requirements",
        "verification": "SYS.5"
    },

    "SYS.3": {
        "phase": "System Architecture",
        "verification": "SYS.4"
    },

    "SWE.1": {
        "phase": "Software Requirements",
        "verification": "SWE.6"
    },

    "SWE.2": {
        "phase": "Software Architecture",
        "verification": "SWE.5"
    },

    "SWE.3": {
        "phase": "Detailed Design & Implementation",
        "verification": "SWE.4"
    },

    "SWE.4": {
        "phase": "Software Unit Verification",
        "verification": "SWE.3"
    },

    "SWE.5": {
        "phase": "Software Integration Verification",
        "verification": "SWE.2"
    },

    "SWE.6": {
        "phase": "Software Verification",
        "verification": "SWE.1"
    },

    "SYS.4": {
        "phase": "System Integration",
        "verification": "SYS.3"
    },

    "SYS.5": {
        "phase": "System Qualification",
        "verification": "SYS.2"
    },

    "VAL.1": {
        "phase": "Validation",
        "verification": "SYS.1"
    }
}


# ============================================================
# SEED DATABASE
# ============================================================

def seed_database():

    db = SessionLocal()

    try:

        # -----------------------------
        # ASPICE PROCESSES
        # -----------------------------

        if db.query(AspiceProcess).count() == 0:

            for code, name, group in ASPICE_PROCESSES:

                process = AspiceProcess(
                    code=code,
                    name=name,
                    process_group=group,
                    description=(
                        f"Automotive SPICE process "
                        f"{code}: {name}"
                    )
                )

                db.add(process)

            db.commit()


        # -----------------------------
        # PROJECT
        # -----------------------------

        project = db.query(Project).first()

        if not project:

            project = Project(
                code="BRAKE-ECU",
                name="ADAS Brake Controller",
                aspice_version="4.0",
                target_capability=2,
                status="Active"
            )

            db.add(project)

            db.commit()


        # -----------------------------
        # RELEASE
        # -----------------------------

        if db.query(Release).count() == 0:

            release = Release(
                project_id=project.id,
                version="2.4.0",
                status="Development",
                release_date=datetime.utcnow()
            )

            db.add(release)


        # -----------------------------
        # REQUIREMENTS
        # -----------------------------

        if db.query(Requirement).count() == 0:

            requirements = [

                Requirement(
                    project_id=project.id,
                    external_id="REQ-SYS-001",
                    title="Vehicle speed shall be monitored",
                    description=(
                        "The system shall continuously "
                        "monitor vehicle speed."
                    ),
                    requirement_type="Functional",
                    level="System",
                    priority="High",
                    status="Approved",
                    source_system="ALM"
                ),

                Requirement(
                    project_id=project.id,
                    external_id="REQ-SYS-002",
                    title="Brake command shall be generated",
                    description=(
                        "The controller shall generate "
                        "the appropriate brake command."
                    ),
                    requirement_type="Functional",
                    level="System",
                    priority="Critical",
                    status="Approved",
                    source_system="ALM"
                ),

                Requirement(
                    project_id=project.id,
                    external_id="REQ-SWE-001",
                    title="Speed validation algorithm",
                    description=(
                        "Software shall validate "
                        "the received vehicle speed."
                    ),
                    requirement_type="Functional",
                    level="Software",
                    priority="High",
                    status="Approved",
                    source_system="PLM"
                ),

                Requirement(
                    project_id=project.id,
                    external_id="REQ-SWE-002",
                    title="Diagnostic fault detection",
                    description=(
                        "Software shall detect "
                        "sensor diagnostic faults."
                    ),
                    requirement_type="Diagnostic",
                    level="Software",
                    priority="Medium",
                    status="Draft",
                    source_system="ALM"
                )
            ]

            for req in requirements:
                db.add(req)


        db.commit()

        # -----------------------------
        # TEST CASES
        # -----------------------------

        if db.query(TestCase).count() == 0:

            test_cases = [

                TestCase(
                    project_id=project.id,
                    external_id="TC-SYS-001",
                    name="Vehicle Speed Test",
                    test_level="System",
                    test_type="Functional",
                    automated=True,
                    status="Passed"
                ),

                TestCase(
                    project_id=project.id,
                    external_id="TC-SWE-001",
                    name="Speed Validation Unit Test",
                    test_level="Unit",
                    test_type="Functional",
                    automated=True,
                    status="Passed"
                ),

                TestCase(
                    project_id=project.id,
                    external_id="TC-SYS-002",
                    name="Brake Command Qualification Test",
                    test_level="System",
                    test_type="Qualification",
                    automated=False,
                    status="Failed"
                )
            ]

            for tc in test_cases:
                db.add(tc)

            db.commit()


        # -----------------------------
        # TRACE LINKS
        # -----------------------------

        if db.query(TraceLink).count() == 0:

            requirements = db.query(
                Requirement
            ).all()

            tests = db.query(
                TestCase
            ).all()

            links = [

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[0].id,
                    target_type="architecture",
                    target_id=1,
                    relation_type="allocated_to"
                ),

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[0].id,
                    target_type="test_case",
                    target_id=tests[0].id,
                    relation_type="verified_by"
                ),

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[1].id,
                    target_type="architecture",
                    target_id=2,
                    relation_type="allocated_to"
                ),

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[1].id,
                    target_type="test_case",
                    target_id=tests[2].id,
                    relation_type="verified_by"
                ),

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[2].id,
                    target_type="software_unit",
                    target_id=1,
                    relation_type="implemented_by"
                ),

                TraceLink(
                    source_type="requirement",
                    source_id=requirements[2].id,
                    target_type="test_case",
                    target_id=tests[1].id,
                    relation_type="verified_by"
                )
            ]

            for link in links:
                db.add(link)

            db.commit()


        # -----------------------------
        # EVIDENCE
        # -----------------------------

        if db.query(Evidence).count() == 0:

            evidence = [

                Evidence(
                    project_id=project.id,
                    title="System Requirements Specification",
                    evidence_type="Requirement Specification",
                    source_type="Document",
                    status="Valid"
                ),

                Evidence(
                    project_id=project.id,
                    title="Software Architecture Document",
                    evidence_type="Architecture",
                    source_type="Document",
                    status="Valid"
                ),

                Evidence(
                    project_id=project.id,
                    title="Unit Test Execution Report",
                    evidence_type="Test Report",
                    source_type="Test Management",
                    status="Valid"
                )
            ]

            for item in evidence:
                db.add(item)

            db.commit()


        # -----------------------------
        # CHANGE REQUEST
        # -----------------------------

        if db.query(ChangeRequest).count() == 0:

            change = ChangeRequest(
                project_id=project.id,
                external_id="CR-001",
                title="Change vehicle speed algorithm",
                reason=(
                    "Improve speed signal filtering "
                    "for noisy sensor input."
                ),
                priority="High",
                status="OPEN"
            )

            db.add(change)

            db.commit()


        print("Database successfully seeded.")

    finally:

        db.close()


seed_database()


# ============================================================
# COMPLIANCE ENGINE
# ============================================================

def calculate_traceability_score(
    db: Session,
    project_id: int
):

    requirements = db.query(
        Requirement
    ).filter(
        Requirement.project_id == project_id
    ).all()

    if not requirements:
        return 0

    covered = 0

    for req in requirements:

        count = db.query(
            TraceLink
        ).filter(
            TraceLink.source_type == "requirement",
            TraceLink.source_id == req.id
        ).count()

        if count > 0:
            covered += 1

    return round(
        (covered / len(requirements)) * 100,
        2
    )


def calculate_test_coverage(
    db: Session,
    project_id: int
):

    requirements = db.query(
        Requirement
    ).filter(
        Requirement.project_id == project_id
    ).all()

    if not requirements:
        return 0

    verified = 0

    for req in requirements:

        test_link = db.query(
            TraceLink
        ).filter(
            TraceLink.source_type == "requirement",
            TraceLink.source_id == req.id,
            TraceLink.target_type == "test_case"
        ).first()

        if test_link:
            verified += 1

    return round(
        verified / len(requirements) * 100,
        2
    )


def calculate_evidence_score(
    db: Session,
    project_id: int
):

    total = db.query(
        Evidence
    ).filter(
        Evidence.project_id == project_id
    ).count()

    valid = db.query(
        Evidence
    ).filter(
        Evidence.project_id == project_id,
        Evidence.status == "Valid"
    ).count()

    if total == 0:
        return 0

    return round(
        valid / total * 100,
        2
    )


def calculate_test_pass_rate(
    db: Session,
    project_id: int
):

    tests = db.query(
        TestCase
    ).filter(
        TestCase.project_id == project_id
    ).all()

    if not tests:
        return 0

    passed = sum(
        1
        for test in tests
        if test.status == "Passed"
    )

    return round(
        passed / len(tests) * 100,
        2
    )


def calculate_gap_health(
    db: Session,
    project_id: int
):

    gaps = db.query(
        Gap
    ).filter(
        Gap.project_id == project_id,
        Gap.status == "OPEN"
    ).all()

    if not gaps:
        return 100

    penalty = 0

    for gap in gaps:

        if gap.severity == "CRITICAL":
            penalty += 20

        elif gap.severity == "HIGH":
            penalty += 10

        elif gap.severity == "MEDIUM":
            penalty += 5

        else:
            penalty += 2

    return max(
        0,
        100 - penalty
    )


def calculate_readiness(
    db: Session,
    project_id: int
):

    traceability = calculate_traceability_score(
        db,
        project_id
    )

    test_coverage = calculate_test_coverage(
        db,
        project_id
    )

    evidence = calculate_evidence_score(
        db,
        project_id
    )

    test_pass_rate = calculate_test_pass_rate(
        db,
        project_id
    )

    gap_health = calculate_gap_health(
        db,
        project_id
    )

    readiness = (

        traceability * 0.25 +

        test_coverage * 0.25 +

        evidence * 0.20 +

        test_pass_rate * 0.15 +

        gap_health * 0.15

    )

    return {

        "traceability": traceability,

        "test_coverage": test_coverage,

        "evidence": evidence,

        "test_pass_rate": test_pass_rate,

        "gap_health": gap_health,

        "overall_readiness": round(
            readiness,
            2
        )
    }


# ============================================================
# TRACEABILITY ENGINE
# ============================================================

def get_traceability(
    db: Session,
    entity_type: str,
    entity_id: int
):

    links = db.query(
        TraceLink
    ).filter(

        (
            (TraceLink.source_type == entity_type)
            &
            (TraceLink.source_id == entity_id)
        )

        |

        (
            (TraceLink.target_type == entity_type)
            &
            (TraceLink.target_id == entity_id)
        )

    ).all()

    result = []

    for link in links:

        result.append({

            "source_type": link.source_type,

            "source_id": link.source_id,

            "target_type": link.target_type,

            "target_id": link.target_id,

            "relationship": link.relation_type

        })

    return result


# ============================================================
# GAP DETECTION ENGINE
# ============================================================

def detect_gaps(
    db: Session,
    project_id: int
):

    requirements = db.query(
        Requirement
    ).filter(
        Requirement.project_id == project_id
    ).all()

    created = []

    for req in requirements:

        existing = db.query(
            Gap
        ).filter(
            Gap.project_id == project_id,
            Gap.title ==
            f"Missing verification for {req.external_id}",
            Gap.status == "OPEN"
        ).first()

        if existing:
            continue

        test_link = db.query(
            TraceLink
        ).filter(
            TraceLink.source_type == "requirement",
            TraceLink.source_id == req.id,
            TraceLink.target_type == "test_case"
        ).first()

        if not test_link:

            gap = Gap(

                project_id=project_id,

                process_code=(
                    "SYS.2"
                    if req.level == "System"
                    else "SWE.1"
                ),

                title=(
                    f"Missing verification for "
                    f"{req.external_id}"
                ),

                description=(
                    f"Requirement '{req.title}' "
                    "has no linked verification test."
                ),

                severity=(
                    "CRITICAL"
                    if req.priority == "Critical"
                    else "HIGH"
                ),

                status="OPEN",

                recommendation=(
                    "Create a verification test "
                    "and establish bidirectional "
                    "traceability."
                )
            )

            db.add(gap)

            created.append(gap)

    db.commit()

    return created


# ============================================================
# CHANGE IMPACT ENGINE
# ============================================================

def calculate_change_impact(
    db: Session,
    change_id: int
):

    visited = set()

    queue = [
        ("change_request", change_id)
    ]

    affected = []

    while queue:

        current_type, current_id = queue.pop(0)

        key = (
            current_type,
            current_id
        )

        if key in visited:
            continue

        visited.add(key)

        links = db.query(
            TraceLink
        ).filter(

            (
                (TraceLink.source_type == current_type)
                &
                (TraceLink.source_id == current_id)
            )

            |

            (
                (TraceLink.target_type == current_type)
                &
                (TraceLink.target_id == current_id)
            )

        ).all()

        for link in links:

            if (
                link.source_type == current_type
                and
                link.source_id == current_id
            ):

                next_type = link.target_type
                next_id = link.target_id

            else:

                next_type = link.source_type
                next_id = link.source_id

            affected.append({

                "type": next_type,

                "id": next_id,

                "relationship":
                    link.relation_type

            })

            queue.append(
                (next_type, next_id)
            )

    return affected


# ============================================================
# API - PROJECTS
# ============================================================

@app.get("/api/projects")
def get_projects(
    db: Session = Depends(get_db)
):

    projects = db.query(
        Project
    ).all()

    return [

        {
            "id": p.id,

            "code": p.code,

            "name": p.name,

            "aspice_version":
                p.aspice_version,

            "target_capability":
                p.target_capability,

            "status":
                p.status
        }

        for p in projects

    ]


@app.post("/api/projects")
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db)
):

    existing = db.query(
        Project
    ).filter(
        Project.code == data.code
    ).first()

    if existing:

        raise HTTPException(
            status_code=400,
            detail="Project already exists"
        )

    project = Project(

        code=data.code,

        name=data.name,

        aspice_version=
            data.aspice_version,

        target_capability=
            data.target_capability
    )

    db.add(project)

    db.commit()

    db.refresh(project)

    return project


# ============================================================
# API - DASHBOARD
# ============================================================

@app.get(
    "/api/projects/{project_id}/dashboard"
)
def project_dashboard(
    project_id: int,
    db: Session = Depends(get_db)
):

    project = db.query(
        Project
    ).filter(
        Project.id == project_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    readiness = calculate_readiness(
        db,
        project_id
    )

    return {

        "project": {

            "id": project.id,

            "code": project.code,

            "name": project.name,

            "aspice":
                project.aspice_version,

            "target_capability":
                project.target_capability

        },

        "metrics": readiness,

        "counts": {

            "requirements":
                db.query(Requirement)
                .filter(
                    Requirement.project_id ==
                    project_id
                )
                .count(),

            "test_cases":
                db.query(TestCase)
                .filter(
                    TestCase.project_id ==
                    project_id
                )
                .count(),

            "evidence":
                db.query(Evidence)
                .filter(
                    Evidence.project_id ==
                    project_id
                )
                .count(),

            "open_gaps":
                db.query(Gap)
                .filter(
                    Gap.project_id ==
                    project_id,
                    Gap.status == "OPEN"
                )
                .count(),

            "risks":
                db.query(Risk)
                .filter(
                    Risk.project_id ==
                    project_id,
                    Risk.status == "OPEN"
                )
                .count()
        }
    }


# ============================================================
# API - REQUIREMENTS
# ============================================================

@app.get("/api/requirements")
def get_requirements(
    project_id: int,
    db: Session = Depends(get_db)
):

    requirements = db.query(
        Requirement
    ).filter(
        Requirement.project_id ==
        project_id
    ).all()

    return [

        {
            "id": r.id,

            "external_id":
                r.external_id,

            "title":
                r.title,

            "level":
                r.level,

            "priority":
                r.priority,

            "status":
                r.status,

            "source":
                r.source_system
        }

        for r in requirements

    ]


@app.post("/api/requirements")
def create_requirement(
    data: RequirementCreate,
    db: Session = Depends(get_db)
):

    requirement = Requirement(
        **data.model_dump()
    )

    db.add(requirement)

    db.commit()

    db.refresh(requirement)

    return requirement


# ============================================================
# API - TRACEABILITY
# ============================================================

@app.post("/api/trace")
def create_trace(
    data: TraceCreate,
    db: Session = Depends(get_db)
):

    link = TraceLink(
        **data.model_dump()
    )

    db.add(link)

    db.commit()

    db.refresh(link)

    return link


@app.get(
    "/api/trace/{entity_type}/{entity_id}"
)
def trace_entity(
    entity_type: str,
    entity_id: int,
    db: Session = Depends(get_db)
):

    return get_traceability(
        db,
        entity_type,
        entity_id
    )


# ============================================================
# API - REQUIREMENT COVERAGE
# ============================================================

@app.get(
    "/api/requirements/{requirement_id}/coverage"
)
def requirement_coverage(
    requirement_id: int,
    db: Session = Depends(get_db)
):

    requirement = db.query(
        Requirement
    ).filter(
        Requirement.id ==
        requirement_id
    ).first()

    if not requirement:

        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    links = get_traceability(
        db,
        "requirement",
        requirement_id
    )

    targets = {
        "architecture": False,
        "software_unit": False,
        "test_case": False
    }

    for link in links:

        if link["source_type"] == "requirement":

            target = link["target_type"]

            if target in targets:
                targets[target] = True

    covered = sum(
        1
        for value in targets.values()
        if value
    )

    percentage = round(
        covered / len(targets) * 100,
        2
    )

    return {

        "requirement":
            requirement.external_id,

        "coverage":
            percentage,

        "trace":
            targets,

        "links":
            links
    }


# ============================================================
# API - EVIDENCE
# ============================================================

@app.post("/api/evidence")
def create_evidence(
    data: EvidenceCreate,
    db: Session = Depends(get_db)
):

    evidence = Evidence(
        **data.model_dump()
    )

    db.add(evidence)

    db.commit()

    db.refresh(evidence)

    return evidence


@app.get("/api/evidence")
def get_evidence(
    project_id: int,
    db: Session = Depends(get_db)
):

    evidence = db.query(
        Evidence
    ).filter(
        Evidence.project_id ==
        project_id
    ).all()

    return [

        {
            "id": e.id,

            "title": e.title,

            "type":
                e.evidence_type,

            "source":
                e.source_type,

            "status":
                e.status,

            "uri":
                e.uri
        }

        for e in evidence

    ]


# ============================================================
# API - GAP ANALYSIS
# ============================================================

@app.post(
    "/api/projects/{project_id}/analyze-gaps"
)
def run_gap_analysis(
    project_id: int,
    db: Session = Depends(get_db)
):

    gaps = detect_gaps(
        db,
        project_id
    )

    return {

        "message":
            "Gap analysis completed",

        "new_gaps":
            len(gaps)
    }


@app.get(
    "/api/projects/{project_id}/gaps"
)
def get_gaps(
    project_id: int,
    db: Session = Depends(get_db)
):

    gaps = db.query(
        Gap
    ).filter(
        Gap.project_id ==
        project_id
    ).all()

    return [

        {
            "id": g.id,

            "process":
                g.process_code,

            "title":
                g.title,

            "description":
                g.description,

            "severity":
                g.severity,

            "status":
                g.status,

            "recommendation":
                g.recommendation
        }

        for g in gaps

    ]


# ============================================================
# API - ASPICE
# ============================================================

@app.get("/api/aspice/processes")
def get_aspice_processes(
    db: Session = Depends(get_db)
):

    processes = db.query(
        AspiceProcess
    ).all()

    return [

        {
            "id": p.id,

            "code":
                p.code,

            "name":
                p.name,

            "group":
                p.process_group,

            "description":
                p.description
        }

        for p in processes

    ]


@app.get("/api/aspice/vmodel")
def get_vmodel():

    return VMODEL_MAPPING


# ============================================================
# API - CHANGE REQUESTS
# ============================================================

@app.post("/api/changes")
def create_change(
    data: ChangeCreate,
    db: Session = Depends(get_db)
):

    change = ChangeRequest(
        **data.model_dump()
    )

    db.add(change)

    db.commit()

    db.refresh(change)

    return change


@app.get(
    "/api/changes/{change_id}/impact"
)
def change_impact(
    change_id: int,
    db: Session = Depends(get_db)
):

    change = db.query(
        ChangeRequest
    ).filter(
        ChangeRequest.id ==
        change_id
    ).first()

    if not change:

        raise HTTPException(
            status_code=404,
            detail="Change request not found"
        )

    impact = calculate_change_impact(
        db,
        change_id
    )

    return {

        "change": {

            "id":
                change.id,

            "external_id":
                change.external_id,

            "title":
                change.title,

            "reason":
                change.reason
        },

        "affected_items":
            impact
    }


# ============================================================
# API - RISKS
# ============================================================

@app.get(
    "/api/projects/{project_id}/risks"
)
def get_risks(
    project_id: int,
    db: Session = Depends(get_db)
):

    risks = db.query(
        Risk
    ).filter(
        Risk.project_id ==
        project_id
    ).all()

    return [

        {
            "id": r.id,

            "title":
                r.title,

            "severity":
                r.severity,

            "probability":
                r.probability,

            "impact":
                r.impact,

            "status":
                r.status
        }

        for r in risks

    ]


# ============================================================
# MAIN WEB DASHBOARD
# ============================================================

@app.get(
    "/",
    response_class=HTMLResponse
)
def dashboard():

    return HTML


# ============================================================
# FRONTEND
# ============================================================

HTML = r"""
<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>REPORT HUB</title>

<style>

* {
    box-sizing: border-box;
}

body {

    margin: 0;

    font-family:
        Arial,
        Helvetica,
        sans-serif;

    background: #f3f5f8;

    color: #172033;
}

.app {

    display: flex;

    min-height: 100vh;
}

.sidebar {

    width: 245px;

    background: #101827;

    color: white;

    padding: 25px 16px;

    position: fixed;

    left: 0;

    top: 0;

    bottom: 0;
}

.logo {

    font-size: 23px;

    font-weight: bold;

    letter-spacing: 1px;
}

.subtitle {

    color: #98a2b3;

    font-size: 12px;

    margin-top: 5px;

    margin-bottom: 30px;
}

.nav {

    margin-top: 10px;
}

.nav button {

    width: 100%;

    background: transparent;

    border: none;

    color: #aeb8c7;

    text-align: left;

    padding: 12px 14px;

    border-radius: 7px;

    cursor: pointer;

    margin-bottom: 4px;

    font-size: 14px;
}

.nav button:hover,
.nav button.active {

    background: #26354b;

    color: white;
}

.main {

    margin-left: 245px;

    width: calc(100% - 245px);

    padding: 30px;
}

.topbar {

    display: flex;

    justify-content: space-between;

    align-items: center;

    margin-bottom: 25px;
}

.topbar h1 {

    margin: 0;

    font-size: 28px;
}

.topbar p {

    color: #667085;

    margin: 7px 0;
}

.project-select {

    padding: 10px 14px;

    border:
        1px solid #d0d5dd;

    border-radius: 7px;

    background: white;
}

.metrics {

    display: grid;

    grid-template-columns:
        repeat(5, 1fr);

    gap: 16px;

    margin-bottom: 20px;
}

.card {

    background: white;

    border:
        1px solid #e4e7ec;

    border-radius: 9px;

    padding: 20px;
}

.card-title {

    color: #667085;

    font-size: 13px;
}

.card-value {

    font-size: 29px;

    font-weight: bold;

    margin-top: 10px;
}

.dashboard-grid {

    display: grid;

    grid-template-columns:
        1.5fr 1fr;

    gap: 20px;
}

.panel {

    background: white;

    border:
        1px solid #e4e7ec;

    border-radius: 9px;

    padding: 22px;

    margin-bottom: 20px;
}

.panel h2 {

    margin-top: 0;

    font-size: 18px;
}

.vmodel {

    display: grid;

    grid-template-columns:
        1fr 1fr;

    gap: 70px;
}

.vnode {

    padding: 14px;

    background: #f8fafc;

    border:
        1px solid #d7dce2;

    border-radius: 7px;

    margin: 10px 0;

    font-weight: bold;

    text-align: center;
}

.vnode span {

    display: block;

    color: #667085;

    font-size: 12px;

    margin-top: 5px;

    font-weight: normal;
}

.implementation {

    background: #172033;

    color: white;

    padding: 15px;

    border-radius: 7px;

    text-align: center;

    margin: 15px 0;
}

.gap {

    border-left:
        4px solid #e55353;

    background: #fafafa;

    padding: 12px;

    margin: 10px 0;

    border-radius: 5px;
}

.gap strong {

    font-size: 13px;
}

.gap p {

    margin: 6px 0;

    font-size: 14px;
}

button.action {

    background: #172033;

    color: white;

    border: none;

    padding: 10px 16px;

    border-radius: 6px;

    cursor: pointer;
}

button.action:hover {

    background: #26354b;
}

table {

    width: 100%;

    border-collapse: collapse;
}

th,
td {

    text-align: left;

    padding: 11px;

    border-bottom:
        1px solid #eaecf0;

    font-size: 13px;
}

th {

    color: #667085;
}

.badge {

    display: inline-block;

    padding: 4px 8px;

    border-radius: 10px;

    background: #eef2f6;

    font-size: 11px;
}

@media(max-width: 1000px) {

    .metrics {

        grid-template-columns:
            repeat(2, 1fr);
    }

    .dashboard-grid {

        grid-template-columns: 1fr;
    }

}

</style>

</head>


<body>


<div class="app">


<aside class="sidebar">

<div class="logo">
REPORT HUB
</div>

<div class="subtitle">
ALM • PLM • ASPICE • V-MODEL
</div>


<div class="nav">

<button
class="active"
onclick="showPage('overview')">

Overview

</button>


<button
onclick="showPage('requirements')">

Requirements

</button>


<button
onclick="showPage('traceability')">

Traceability

</button>


<button
onclick="showPage('aspice')">

ASPICE

</button>


<button
onclick="showPage('vmodel')">

V-Model

</button>


<button
onclick="showPage('evidence')">

Evidence

</button>


<button
onclick="showPage('gaps')">

Gap Analysis

</button>


<button
onclick="showPage('changes')">

Change Impact

</button>


<button
onclick="showPage('reports')">

Reports

</button>

</div>

</aside>


<main class="main">


<div class="topbar">

<div>

<h1>
Engineering Dashboard
</h1>

<p>
Automotive Engineering Compliance Hub
</p>

</div>


<select
class="project-select"
id="project">

<option value="1">
BRAKE-ECU
</option>

</select>

</div>


<!-- ================================================= -->
<!-- OVERVIEW -->
<!-- ================================================= -->

<div id="overview">


<div class="metrics">


<div class="card">

<div class="card-title">
Overall Readiness
</div>

<div
class="card-value"
id="readiness">

--

</div>

</div>


<div class="card">

<div class="card-title">
Traceability
</div>

<div
class="card-value"
id="traceability">

--

</div>

</div>


<div class="card">

<div class="card-title">
Test Coverage
</div>

<div
class="card-value"
id="testCoverage">

--

</div>

</div>


<div class="card">

<div class="card-title">
Evidence
</div>

<div
class="card-value"
id="evidence">

--

</div>

</div>


<div class="card">

<div class="card-title">
Open Gaps
</div>

<div
class="card-value"
id="openGaps">

--

</div>

</div>

</div>


<div class="dashboard-grid">


<div class="panel">

<h2>
V-Model / Engineering Lifecycle
</h2>


<div class="vmodel">


<div>

<div class="vnode">

SYS.1

<span>
Stakeholder Requirements
</span>

</div>


<div class="vnode">

SYS.2

<span>
System Requirements
</span>

</div>


<div class="vnode">

SYS.3

<span>
System Architecture
</span>

</div>


<div class="vnode">

SWE.1

<span>
Software Requirements
</span>

</div>


<div class="vnode">

SWE.2

<span>
Software Architecture
</span>

</div>


<div class="vnode">

SWE.3

<span>
Detailed Design
</span>

</div>


<div class="implementation">

IMPLEMENTATION

</div>

</div>


<div>

<div class="vnode">

VAL.1

<span>
Validation
</span>

</div>


<div class="vnode">

SYS.5

<span>
System Qualification
</span>

</div>


<div class="vnode">

SYS.4

<span>
System Integration
</span>

</div>


<div class="vnode">

SWE.6

<span>
Software Verification
</span>

</div>


<div class="vnode">

SWE.5

<span>
Integration Verification
</span>

</div>


<div class="vnode">

SWE.4

<span>
Unit Verification
</span>

</div>

</div>


</div>

</div>


<div class="panel">

<h2>
Critical Gaps
</h2>

<div id="dashboardGaps">

Loading...

</div>

<button
class="action"
onclick="runGapAnalysis()">

Run Dynamic Gap Analysis

</button>

</div>


</div>

</div>


<!-- ================================================= -->
<!-- REQUIREMENTS -->
<!-- ================================================= -->

<div id="requirements"
style="display:none">

<div class="panel">

<h2>
Requirements
</h2>

<table>

<thead>

<tr>

<th>ID</th>

<th>Title</th>

<th>Level</th>

<th>Priority</th>

<th>Status</th>

<th>Source</th>

</tr>

</thead>

<tbody id="requirementsTable">

</tbody>

</table>

</div>

</div>


<!-- ================================================= -->
<!-- TRACEABILITY -->
<!-- ================================================= -->

<div id="traceability"
style="display:none">

<div class="panel">

<h2>
Traceability Matrix
</h2>

<p>
Requirement → Architecture → Software → Test
</p>

<table>

<thead>

<tr>

<th>Requirement</th>

<th>Architecture</th>

<th>Software Unit</th>

<th>Test Case</th>

</tr>

</thead>

<tbody id="traceTable">

</tbody>

</table>

</div>

</div>


<!-- ================================================= -->
<!-- ASPICE -->
<!-- ================================================= -->

<div id="aspice"
style="display:none">

<div class="panel">

<h2>
ASPICE Process Coverage
</h2>

<table>

<thead>

<tr>

<th>Process</th>

<th>Name</th>

<th>Group</th>

<th>V-Model Phase</th>

<th>Verification</th>

</tr>

</thead>

<tbody id="aspiceTable">

</tbody>

</table>

</div>

</div>


<!-- ================================================= -->
<!-- V-MODEL -->
<!-- ================================================= -->

<div id="vmodel"
style="display:none">

<div class="panel">

<h2>
ASPICE ↔ V-Model Mapping
</h2>

<div id="vmodelData">

</div>

</div>

</div>


<!-- ================================================= -->
<!-- EVIDENCE -->
<!-- ================================================= -->

<div id="evidence"
style="display:none">

<div class="panel">

<h2>
Evidence Repository
</h2>

<table>

<thead>

<tr>

<th>ID</th>

<th>Evidence</th>

<th>Type</th>

<th>Source</th>

<th>Status</th>

</tr>

</thead>

<tbody id="evidenceTable">

</tbody>

</table>

</div>

</div>


<!-- ================================================= -->
<!-- GAPS -->
<!-- ================================================= -->

<div id="gaps"
style="display:none">

<div class="panel">

<h2>
Dynamic Compliance Gap Analysis
</h2>

<button
class="action"
onclick="runGapAnalysis()">

Analyze Project

</button>

<div id="gapPage">

</div>

</div>

</div>


<!-- ================================================= -->
<!-- CHANGE IMPACT -->
<!-- ================================================= -->

<div id="changes"
style="display:none">

<div class="panel">

<h2>
Change Impact Analysis
</h2>

<p>
Change Request: CR-001
</p>

<button
class="action"
onclick="loadImpact()">

Calculate Impact

</button>

<div id="impact">

</div>

</div>

</div>


<!-- ================================================= -->
<!-- REPORTS -->
<!-- ================================================= -->

<div id="reports"
style="display:none">

<div class="panel">

<h2>
Engineering Reports
</h2>

<p>
The report layer can generate:
</p>

<ul>

<li>
ASPICE Readiness Report
</li>

<li>
Requirements Traceability Matrix
</li>

<li>
Verification & Validation Report
</li>

<li>
Gap Analysis Report
</li>

<li>
Change Impact Report
</li>

<li>
Release Readiness Report
</li>

<li>
Audit Evidence Package
</li>

</ul>

<button
class="action"
onclick="window.print()">

Generate / Print Report

</button>

</div>

</div>


</main>

</div>


<script>


// ========================================================
// PAGE NAVIGATION
// ========================================================

function showPage(page) {

    const pages = [

        "overview",
        "requirements",
        "traceability",
        "aspice",
        "vmodel",
        "evidence",
        "gaps",
        "changes",
        "reports"

    ];


    pages.forEach(

        p => {

            document.getElementById(
                p
            ).style.display =
                p === page
                ? "block"
                : "none";

        }

    );


    if(page === "requirements") {

        loadRequirements();

    }


    if(page === "traceability") {

        loadTraceability();

    }


    if(page === "aspice") {

        loadAspice();

    }


    if(page === "vmodel") {

        loadVModel();

    }


    if(page === "evidence") {

        loadEvidence();

    }


    if(page === "gaps") {

        loadGaps();

    }

}


// ========================================================
// DASHBOARD
// ========================================================

async function loadDashboard() {

    const response =
        await fetch(
            "/api/projects/1/dashboard"
        );


    const data =
        await response.json();


    document.getElementById(
        "readiness"
    ).innerText =
        data.metrics.overall_readiness
        + "%";


    document.getElementById(
        "traceability"
    ).innerText =
        data.metrics.traceability
        + "%";


    document.getElementById(
        "testCoverage"
    ).innerText =
        data.metrics.test_coverage
        + "%";


    document.getElementById(
        "evidence"
    ).innerText =
        data.metrics.evidence
        + "%";


    document.getElementById(
        "openGaps"
    ).innerText =
        data.counts.open_gaps;


    loadDashboardGaps();

}


// ========================================================
// REQUIREMENTS
// ========================================================

async function loadRequirements() {

    const response =
        await fetch(
            "/api/requirements?project_id=1"
        );


    const data =
        await response.json();


    const table =
        document.getElementById(
            "requirementsTable"
        );


    table.innerHTML = "";


    data.forEach(

        r => {

            table.innerHTML += `

            <tr>

                <td>${r.external_id}</td>

                <td>${r.title}</td>

                <td>${r.level}</td>

                <td>
                    <span class="badge">
                    ${r.priority}
                    </span>
                </td>

                <td>${r.status}</td>

                <td>${r.source}</td>

            </tr>

            `;

        }

    );

}


// ========================================================
// TRACEABILITY
// ========================================================

async function loadTraceability() {

    const reqResponse =
        await fetch(
            "/api/requirements?project_id=1"
        );


    const requirements =
        await reqResponse.json();


    const table =
        document.getElementById(
            "traceTable"
        );


    table.innerHTML = "";


    for(
        const req of requirements
    ) {

        const response =
            await fetch(
                `/api/requirements/${req.id}/coverage`
            );


        const data =
            await response.json();


        table.innerHTML += `

        <tr>

            <td>
                ${req.external_id}
            </td>

            <td>
                ${
                    data.trace.architecture
                    ? "✓"
                    : "✗"
                }
            </td>

            <td>
                ${
                    data.trace.software_unit
                    ? "✓"
                    : "✗"
                }
            </td>

            <td>
                ${
                    data.trace.test_case
                    ? "✓"
                    : "✗"
                }
            </td>

        </tr>

        `;

    }

}


// ========================================================
// ASPICE
// ========================================================

async function loadAspice() {

    const response =
        await fetch(
            "/api/aspice/processes"
        );


    const processes =
        await response.json();


    const mappingResponse =
        await fetch(
            "/api/aspice/vmodel"
        );


    const mapping =
        await mappingResponse.json();


    const table =
        document.getElementById(
            "aspiceTable"
        );


    table.innerHTML = "";


    processes.forEach(

        p => {

            const m =
                mapping[p.code];


            table.innerHTML += `

            <tr>

                <td>
                    <strong>
                    ${p.code}
                    </strong>
                </td>

                <td>
                    ${p.name}
                </td>

                <td>
                    ${p.group}
                </td>

                <td>
                    ${m ? m.phase : "-"}
                </td>

                <td>
                    ${m ? m.verification : "-"}
                </td>

            </tr>

            `;

        }

    );

}


// ========================================================
// V-MODEL
// ========================================================

async function loadVModel() {

    const response =
        await fetch(
            "/api/aspice/vmodel"
        );


    const data =
        await response.json();


    const container =
        document.getElementById(
            "vmodelData"
        );


    container.innerHTML = "";


    Object.entries(data).forEach(

        ([process, info]) => {

            container.innerHTML += `

            <div class="gap"
            style="border-left:4px solid #172033">

                <strong>
                    ${process}
                </strong>

                <p>
                    ${info.phase}
                </p>

                <small>
                    Verification:
                    ${info.verification}
                </small>

            </div>

            `;

        }

    );

}


// ========================================================
// EVIDENCE
// ========================================================

async function loadEvidence() {

    const response =
        await fetch(
            "/api/evidence?project_id=1"
        );


    const data =
        await response.json();


    const table =
        document.getElementById(
            "evidenceTable"
        );


    table.innerHTML = "";


    data.forEach(

        e => {

            table.innerHTML += `

            <tr>

                <td>${e.id}</td>

                <td>${e.title}</td>

                <td>${e.type}</td>

                <td>${e.source}</td>

                <td>${e.status}</td>

            </tr>

            `;

        }

    );

}


// ========================================================
// GAP ANALYSIS
// ========================================================

async function runGapAnalysis() {

    await fetch(
        "/api/projects/1/analyze-gaps",
        {
            method: "POST"
        }
    );


    await loadGaps();

    await loadDashboard();

}


async function loadGaps() {

    const response =
        await fetch(
            "/api/projects/1/gaps"
        );


    const gaps =
        await response.json();


    const containers = [

        document.getElementById(
            "dashboardGaps"
        ),

        document.getElementById(
            "gapPage"
        )

    ];


    containers.forEach(

        container => {

            if(!container)
                return;


            container.innerHTML = "";


            if(gaps.length === 0) {

                container.innerHTML =
                    "<p>No open gaps.</p>";

                return;

            }


            gaps.forEach(

                gap => {

                    container.innerHTML += `

                    <div class="gap">

                        <strong>
                            ${gap.process}
                            -
                            ${gap.severity}
                        </strong>

                        <p>
                            ${gap.title}
                        </p>

                        <small>
                            ${gap.recommendation}
                        </small>

                    </div>

                    `;

                }

            );

        }

    );

}


// ========================================================
// CHANGE IMPACT
// ========================================================

async function loadImpact() {

    const response =
        await fetch(
            "/api/changes/1/impact"
        );


    const data =
        await response.json();


    const container =
        document.getElementById(
            "impact"
        );


    container.innerHTML = `

    <h3>
        ${data.change.external_id}
    </h3>

    <p>
        ${data.change.title}
    </p>

    <h4>
        Affected Engineering Items
    </h4>

    `;


    data.affected_items.forEach(

        item => {

            container.innerHTML += `

            <div class="gap">

                <strong>
                    ${item.type}
                </strong>

                <p>
                    ID: ${item.id}
                </p>

                <small>
                    ${item.relationship}
                </small>

            </div>

            `;

        }

    );

}


// ========================================================
// START
// ========================================================

loadDashboard();

</script>


</body>

</html>
"""


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )