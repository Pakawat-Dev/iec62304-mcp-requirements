"""
Database operations for IEC 62304 requirement management
Using aiosqlite for async database operations
"""
import aiosqlite
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
from models import (
    Requirement, RequirementHistory, TraceabilityLink, 
    RiskControl, RequirementStatus, RequirementCategory
)


class RequirementDatabase:
    """Database manager for requirements with full IEC 62304 compliance"""
    
    def __init__(self, db_path: str = "data/requirements.db"):
        self.db_path = db_path
        # Ensure data directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    async def initialize(self):
        """Initialize database with required tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Create requirements table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS requirements (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    created_by TEXT NOT NULL,
                    safety_classification TEXT NOT NULL,
                    rationale TEXT,
                    acceptance_criteria TEXT
                )
            """)
            
            # Create requirements history table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS requirements_history (
                    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requirement_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    changed_at TIMESTAMP NOT NULL,
                    changed_by TEXT NOT NULL,
                    change_reason TEXT NOT NULL,
                    FOREIGN KEY (requirement_id) REFERENCES requirements(id)
                )
            """)
            
            # Create traceability links table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS traceability_links (
                    link_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    target_type TEXT NOT NULL,
                    link_type TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    description TEXT,
                    FOREIGN KEY (source_id) REFERENCES requirements(id)
                )
            """)
            
            # Create risk controls table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS risk_controls (
                    risk_id TEXT PRIMARY KEY,
                    hazard_description TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    probability TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    control_measures TEXT NOT NULL,
                    requirement_id TEXT,
                    FOREIGN KEY (requirement_id) REFERENCES requirements(id)
                )
            """)
            
            # Create indexes for performance
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_req_status 
                ON requirements(status)
            """)
            
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_req_category 
                ON requirements(category)
            """)
            
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_trace_source 
                ON traceability_links(source_id)
            """)
            
            await db.commit()
    
    async def create_requirement(self, req: Requirement) -> str:
        """
        Create new requirement
        IEC 62304 Section 5.2.2 - Document software requirements
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO requirements (
                    id, title, description, category, priority, status,
                    version, created_at, updated_at, created_by,
                    safety_classification, rationale, acceptance_criteria
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                req.id, req.title, req.description, req.category.value,
                req.priority.value, req.status.value, req.version,
                req.created_at, req.updated_at, req.created_by,
                req.safety_classification.value, req.rationale,
                req.acceptance_criteria
            ))
            
            # Create initial history entry
            await db.execute("""
                INSERT INTO requirements_history (
                    requirement_id, version, title, description,
                    changed_at, changed_by, change_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                req.id, req.version, req.title, req.description,
                req.created_at, req.created_by, "Initial creation"
            ))
            
            await db.commit()
        
        return req.id
    
    async def get_requirement(self, req_id: str) -> Optional[Requirement]:
        """Retrieve requirement by ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM requirements WHERE id = ?", (req_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return Requirement(**dict(row))
                return None
    
    async def update_requirement(
        self, req_id: str, updates: Dict[str, Any], 
        changed_by: str, change_reason: str
    ) -> bool:
        """
        Update requirement with version control
        IEC 62304 Section 8 - Configuration management
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Get current requirement
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM requirements WHERE id = ?", (req_id,)
            ) as cursor:
                current = await cursor.fetchone()
                if not current:
                    return False
            
            current_dict = dict(current)
            new_version = current_dict['version'] + 1
            
            # Update fields
            set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
            set_clause += ", version = ?, updated_at = ?"
            values = list(updates.values()) + [new_version, datetime.now(), req_id]
            
            await db.execute(
                f"UPDATE requirements SET {set_clause} WHERE id = ?",
                values
            )
            
            # Add to history
            await db.execute("""
                INSERT INTO requirements_history (
                    requirement_id, version, title, description,
                    changed_at, changed_by, change_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                req_id, new_version,
                updates.get('title', current_dict['title']),
                updates.get('description', current_dict['description']),
                datetime.now(), changed_by, change_reason
            ))
            
            await db.commit()
        
        return True
    
    async def get_requirement_history(
        self, req_id: str
    ) -> List[RequirementHistory]:
        """
        Get complete version history
        IEC 62304 Section 8.1.2 - Change history
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT * FROM requirements_history 
                   WHERE requirement_id = ? 
                   ORDER BY version DESC""",
                (req_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [RequirementHistory(**dict(row)) for row in rows]
    
    async def create_traceability_link(
        self, link: TraceabilityLink
    ) -> int:
        """
        Create traceability link
        IEC 62304 Section 5.1.1 - Requirements traceability
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO traceability_links (
                    source_id, source_type, target_id, target_type,
                    link_type, created_at, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                link.source_id, link.source_type, link.target_id,
                link.target_type, link.link_type.value,
                link.created_at, link.description
            ))
            
            link_id = cursor.lastrowid
            await db.commit()
        
        return link_id
    
    async def get_traceability_links(
        self, artifact_id: str, direction: str = "both"
    ) -> List[TraceabilityLink]:
        """
        Get all traceability links for an artifact
        Direction: 'forward', 'backward', or 'both'
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            if direction == "forward":
                query = "SELECT * FROM traceability_links WHERE source_id = ?"
            elif direction == "backward":
                query = "SELECT * FROM traceability_links WHERE target_id = ?"
            else:
                query = """SELECT * FROM traceability_links 
                          WHERE source_id = ? OR target_id = ?"""
            
            params = (artifact_id,) if direction != "both" else (artifact_id, artifact_id)
            
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [TraceabilityLink(**dict(row)) for row in rows]
    
    async def search_requirements(
        self, 
        status: Optional[str] = None,
        category: Optional[str] = None,
        safety_class: Optional[str] = None,
        search_text: Optional[str] = None
    ) -> List[Requirement]:
        """Search requirements with filters"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            query = "SELECT * FROM requirements WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status)
            
            if category:
                query += " AND category = ?"
                params.append(category)
            
            if safety_class:
                query += " AND safety_classification = ?"
                params.append(safety_class)
            
            if search_text:
                query += " AND (title LIKE ? OR description LIKE ?)"
                search_param = f"%{search_text}%"
                params.extend([search_param, search_param])
            
            query += " ORDER BY id"
            
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [Requirement(**dict(row)) for row in rows]
    
    async def create_risk_control(self, risk: RiskControl) -> str:
        """Create risk control with requirement linkage"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO risk_controls (
                    risk_id, hazard_description, severity, probability,
                    risk_level, control_measures, requirement_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                risk.risk_id, risk.hazard_description, risk.severity,
                risk.probability, risk.risk_level, risk.control_measures,
                risk.requirement_id
            ))
            
            await db.commit()
        
        return risk.risk_id
    
    async def get_requirement_stats(self) -> Dict[str, Any]:
        """Get statistics for dashboard"""
        async with aiosqlite.connect(self.db_path) as db:
            # Total requirements
            async with db.execute(
                "SELECT COUNT(*) as total FROM requirements"
            ) as cursor:
                total = (await cursor.fetchone())[0]
            
            # By status
            async with db.execute("""
                SELECT status, COUNT(*) as count 
                FROM requirements 
                GROUP BY status
            """) as cursor:
                status_counts = {row[0]: row[1] async for row in cursor}
            
            # By category
            async with db.execute("""
                SELECT category, COUNT(*) as count 
                FROM requirements 
                GROUP BY category
            """) as cursor:
                category_counts = {row[0]: row[1] async for row in cursor}
            
            # Traceability coverage
            async with db.execute("""
                SELECT COUNT(DISTINCT source_id) as traced
                FROM traceability_links
                WHERE source_type = 'requirement'
            """) as cursor:
                traced = (await cursor.fetchone())[0]
            
            return {
                "total_requirements": total,
                "by_status": status_counts,
                "by_category": category_counts,
                "traceability_coverage": f"{(traced/total*100):.1f}%" if total > 0 else "0%"
            }