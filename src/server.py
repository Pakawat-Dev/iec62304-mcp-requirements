#!/usr/bin/env python3
"""
IEC 62304 Class C MCP Server for Software Requirement Management
Fixed version for Claude Desktop integration
"""
import asyncio
import sys
from datetime import datetime
from typing import Optional
from mcp.server.fastmcp import FastMCP
from pathlib import Path

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent))

from models import (
    Requirement, TraceabilityLink, RiskControl,
    RequirementCategory, RequirementPriority, RequirementStatus,
    SafetyClassification, LinkType
)
from database import RequirementDatabase
from traceability import TraceabilityManager

# Initialize FastMCP server
mcp = FastMCP("IEC 62304 Requirements Manager")

# Initialize database and traceability manager
db = RequirementDatabase()
trace_mgr = TraceabilityManager(db)


@mcp.tool()
async def create_requirement(
    req_id: str,
    title: str,
    description: str,
    category: str,
    priority: str,
    created_by: str,
    safety_classification: str = "class_c",
    rationale: str = "",
    acceptance_criteria: str = ""
) -> str:
    """
    Create a new software requirement (IEC 62304 Section 5.2.2)
    
    Args:
        req_id: Unique requirement ID (e.g., SWR-001)
        title: Short descriptive title (10-200 chars)
        description: Detailed requirement description (min 20 chars)
        category: functional, performance, interface, safety, security, usability
        priority: critical, high, medium, low
        created_by: Name of person creating requirement
        safety_classification: class_a, class_b, or class_c (default: class_c)
        rationale: Justification for the requirement (optional)
        acceptance_criteria: Verification criteria (optional)
    
    Returns:
        Success message with requirement ID
    
    Example:
        create_requirement(
            req_id="SWR-001",
            title="User Authentication Required",
            description="The system shall authenticate users using bcrypt algorithm with minimum 12 rounds before granting access to patient data",
            category="security",
            priority="critical",
            created_by="John Doe",
            rationale="Required for HIPAA compliance"
        )
    """
    try:
        requirement = Requirement(
            id=req_id,
            title=title,
            description=description,
            category=RequirementCategory(category),
            priority=RequirementPriority(priority),
            status=RequirementStatus.DRAFT,
            created_by=created_by,
            safety_classification=SafetyClassification(safety_classification),
            rationale=rationale if rationale else None,
            acceptance_criteria=acceptance_criteria if acceptance_criteria else None
        )
        
        created_id = await db.create_requirement(requirement)
        
        return f"✅ Requirement {created_id} created successfully. Status: DRAFT"
    
    except ValueError as e:
        return f"❌ Validation Error: {str(e)}"
    except Exception as e:
        return f"❌ Error creating requirement: {str(e)}"


@mcp.tool()
async def get_requirement(req_id: str) -> str:
    """
    Retrieve a requirement by ID
    
    Args:
        req_id: Requirement ID (e.g., SWR-001)
    
    Returns:
        Formatted requirement details including traceability links
    """
    try:
        req = await db.get_requirement(req_id)
        
        if not req:
            return f"❌ Requirement {req_id} not found"
        
        output = f"""
📋 **Requirement: {req.id}**

**Title:** {req.title}

**Description:** {req.description}

**Details:**
- Category: {req.category.value.title()}
- Priority: {req.priority.value.title()}
- Status: {req.status.value.title()}
- Safety Class: {req.safety_classification.value.upper()}
- Version: {req.version}
- Created by: {req.created_by}
- Created: {req.created_at.strftime('%Y-%m-%d %H:%M')}
- Updated: {req.updated_at.strftime('%Y-%m-%d %H:%M')}
"""
        
        if req.rationale:
            output += f"\n**Rationale:** {req.rationale}"
        
        if req.acceptance_criteria:
            output += f"\n**Acceptance Criteria:** {req.acceptance_criteria}"
        
        # Get traceability links
        links = await db.get_traceability_links(req.id, "both")
        if links:
            output += "\n\n**Traceability Links:**\n"
            for link in links:
                output += f"- {link.link_type.value}: {link.target_id}\n"
        
        return output
    
    except Exception as e:
        return f"❌ Error retrieving requirement: {str(e)}"


@mcp.tool()
async def update_requirement(
    req_id: str,
    changed_by: str,
    change_reason: str,
    title: str = "",
    description: str = "",
    status: str = "",
    priority: str = ""
) -> str:
    """
    Update requirement with version control (IEC 62304 Section 8)
    
    Args:
        req_id: Requirement ID to update
        changed_by: Name of person making change
        change_reason: Reason for the change (required for audit)
        title: New title (optional)
        description: New description (optional)
        status: New status - draft, reviewed, approved, implemented, verified (optional)
        priority: New priority - critical, high, medium, low (optional)
    
    Returns:
        Success message with new version number
    """
    try:
        updates = {}
        if title:
            updates['title'] = title
        if description:
            updates['description'] = description
        if status:
            updates['status'] = status
        if priority:
            updates['priority'] = priority
        
        if not updates:
            return "❌ No updates provided. Please specify at least one field to update."
        
        success = await db.update_requirement(
            req_id, updates, changed_by, change_reason
        )
        
        if success:
            req = await db.get_requirement(req_id)
            return f"✅ Requirement {req_id} updated to version {req.version}. Change: {change_reason}"
        else:
            return f"❌ Requirement {req_id} not found"
    
    except Exception as e:
        return f"❌ Error updating requirement: {str(e)}"


@mcp.tool()
async def get_requirement_history(req_id: str) -> str:
    """
    Get complete version history (IEC 62304 Section 8.1.2)
    
    Args:
        req_id: Requirement ID
    
    Returns:
        Formatted version history with all changes
    """
    try:
        history = await db.get_requirement_history(req_id)
        
        if not history:
            return f"❌ No history found for requirement {req_id}"
        
        output = f"📜 **Version History for {req_id}**\n\n"
        
        for entry in history:
            output += f"**Version {entry.version}** - {entry.changed_at.strftime('%Y-%m-%d %H:%M')}\n"
            output += f"- Changed by: {entry.changed_by}\n"
            output += f"- Reason: {entry.change_reason}\n"
            output += f"- Title: {entry.title}\n\n"
        
        return output
    
    except Exception as e:
        return f"❌ Error retrieving history: {str(e)}"


@mcp.tool()
async def create_traceability_link(
    source_id: str,
    source_type: str,
    target_id: str,
    target_type: str,
    link_type: str,
    description: str = ""
) -> str:
    """
    Create traceability link (IEC 62304 Section 5.1.1)
    
    Args:
        source_id: Source artifact ID (e.g., SWR-001)
        source_type: requirement, design, test, or risk
        target_id: Target artifact ID (e.g., DESIGN-001)
        target_type: requirement, design, test, or risk
        link_type: derives_from, implements, verifies, mitigates, or relates_to
        description: Optional link description
    
    Returns:
        Success message with link ID
    
    Example:
        create_traceability_link(
            source_id="SWR-001",
            source_type="requirement",
            target_id="DESIGN-AUTH-001",
            target_type="design",
            link_type="implements"
        )
    """
    try:
        link = TraceabilityLink(
            source_id=source_id,
            source_type=source_type,
            target_id=target_id,
            target_type=target_type,
            link_type=LinkType(link_type),
            description=description if description else None
        )
        
        link_id = await db.create_traceability_link(link)
        
        return f"✅ Traceability link created (ID: {link_id}): {source_id} → {target_id}"
    
    except Exception as e:
        return f"❌ Error creating link: {str(e)}"


@mcp.tool()
async def search_requirements(
    status: str = "",
    category: str = "",
    safety_class: str = "",
    search_text: str = ""
) -> str:
    """
    Search and filter requirements
    
    Args:
        status: Filter by status - draft, reviewed, approved, implemented, verified (optional)
        category: Filter by category - functional, performance, interface, safety, security, usability (optional)
        safety_class: Filter by safety classification - class_a, class_b, class_c (optional)
        search_text: Search in title and description (optional)
    
    Returns:
        List of matching requirements
    """
    try:
        requirements = await db.search_requirements(
            status=status if status else None,
            category=category if category else None,
            safety_class=safety_class if safety_class else None,
            search_text=search_text if search_text else None
        )
        
        if not requirements:
            return "No requirements found matching the criteria"
        
        output = f"🔍 **Found {len(requirements)} requirement(s)**\n\n"
        
        for req in requirements:
            output += f"**{req.id}**: {req.title}\n"
            output += f"   Status: {req.status.value} | Category: {req.category.value} | Priority: {req.priority.value}\n\n"
        
        return output
    
    except Exception as e:
        return f"❌ Error searching requirements: {str(e)}"


@mcp.tool()
async def generate_traceability_matrix(
    export_path: str = "docs/traceability_matrix.csv"
) -> str:
    """
    Generate complete traceability matrix (IEC 62304 Section 5.1.1)
    
    Args:
        export_path: File path for CSV export (default: docs/traceability_matrix.csv)
    
    Returns:
        Success message with file path
    """
    try:
        filepath = await trace_mgr.export_matrix_to_csv(export_path)
        return f"✅ Traceability matrix exported to: {filepath}"
    
    except Exception as e:
        return f"❌ Error generating matrix: {str(e)}"


@mcp.tool()
async def generate_srs_document(
    export_path: str = "docs/SRS_Document.md"
) -> str:
    """
    Generate Software Requirements Specification (IEC 62304 Section 5.2.6)
    
    Args:
        export_path: File path for SRS document (default: docs/SRS_Document.md)
    
    Returns:
        Success message with file path
    """
    try:
        filepath = await trace_mgr.generate_srs_document(export_path)
        return f"✅ SRS document generated: {filepath}"
    
    except Exception as e:
        return f"❌ Error generating SRS: {str(e)}"


@mcp.tool()
async def get_dashboard_statistics() -> str:
    """
    Get requirements dashboard statistics
    
    Returns:
        Formatted statistics summary including counts by status, category, and traceability coverage
    """
    try:
        stats = await db.get_requirement_stats()
        
        output = "📊 **Requirements Dashboard**\n\n"
        output += f"**Total Requirements:** {stats['total_requirements']}\n\n"
        
        output += "**By Status:**\n"
        for status, count in stats['by_status'].items():
            output += f"- {status.title()}: {count}\n"
        
        output += "\n**By Category:**\n"
        for category, count in stats['by_category'].items():
            output += f"- {category.title()}: {count}\n"
        
        output += f"\n**Traceability Coverage:** {stats['traceability_coverage']}\n"
        
        return output
    
    except Exception as e:
        return f"❌ Error retrieving statistics: {str(e)}"


@mcp.tool()
async def create_risk_control(
    risk_id: str,
    hazard_description: str,
    severity: str,
    probability: str,
    control_measures: str,
    requirement_id: str = ""
) -> str:
    """
    Create risk control with requirement linkage (ISO 14971 integration)
    
    Args:
        risk_id: Unique risk ID (e.g., RK-001)
        hazard_description: Description of the hazard
        severity: Catastrophic, Critical, Marginal, or Negligible
        probability: Frequent, Probable, Occasional, Remote, or Improbable
        control_measures: Risk mitigation measures description
        requirement_id: Linked requirement ID (optional)
    
    Returns:
        Success message with risk ID and calculated risk level
    """
    try:
        # Calculate risk level (simplified)
        severity_levels = {"catastrophic": 4, "critical": 3, "marginal": 2, "negligible": 1}
        prob_levels = {"frequent": 5, "probable": 4, "occasional": 3, "remote": 2, "improbable": 1}
        
        sev_val = severity_levels.get(severity.lower(), 1)
        prob_val = prob_levels.get(probability.lower(), 1)
        risk_score = sev_val * prob_val
        
        if risk_score >= 15:
            risk_level = "High"
        elif risk_score >= 8:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        risk = RiskControl(
            risk_id=risk_id,
            hazard_description=hazard_description,
            severity=severity,
            probability=probability,
            risk_level=risk_level,
            control_measures=control_measures,
            requirement_id=requirement_id if requirement_id else None
        )
        
        created_id = await db.create_risk_control(risk)
        
        # Create traceability link if requirement specified
        if requirement_id:
            link = TraceabilityLink(
                source_id=requirement_id,
                source_type="requirement",
                target_id=risk_id,
                target_type="risk",
                link_type=LinkType.MITIGATES,
                description=f"Requirement mitigates {risk_id}"
            )
            await db.create_traceability_link(link)
        
        return f"✅ Risk control {created_id} created. Risk Level: {risk_level}"
    
    except Exception as e:
        return f"❌ Error creating risk control: {str(e)}"


# This is the critical part for Claude Desktop integration
if __name__ == "__main__":
    # Initialize database before starting server
    async def init():
        await db.initialize()
        print("✅ Database initialized", file=sys.stderr)
    
    asyncio.run(init())
    
    # Run the MCP server
    mcp.run()