"""
Traceability matrix generation for IEC 62304 compliance
Section 5.1.1 - Requirements shall be traceable
"""
from typing import List, Dict
import csv
from datetime import datetime
from models import TraceabilityMatrix, Requirement, TraceabilityLink
from database import RequirementDatabase


class TraceabilityManager:
    """Generate and manage traceability matrices"""
    
    def __init__(self, db: RequirementDatabase):
        self.db = db
    
    async def generate_full_matrix(self) -> List[TraceabilityMatrix]:
        """
        Generate complete traceability matrix
        IEC 62304 Section 5.1.1 (c) - Document traceability
        """
        requirements = await self.db.search_requirements()
        matrix_data = []
        
        for req in requirements:
            # Get all traceability links
            links = await self.db.get_traceability_links(req.id, "both")
            
            linked_risks = []
            linked_designs = []
            linked_tests = []
            
            for link in links:
                if link.target_type == "risk":
                    linked_risks.append(link.target_id)
                elif link.target_type == "design":
                    linked_designs.append(link.target_id)
                elif link.target_type == "test":
                    linked_tests.append(link.target_id)
            
            # Determine verification status
            verification_status = "Not Verified"
            if req.status.value == "verified":
                verification_status = "Verified"
            elif req.status.value == "implemented" and linked_tests:
                verification_status = "Test Ready"
            
            matrix_entry = TraceabilityMatrix(
                requirement_id=req.id,
                requirement_title=req.title,
                category=req.category.value,
                status=req.status.value,
                linked_risks=linked_risks,
                linked_designs=linked_designs,
                linked_tests=linked_tests,
                verification_status=verification_status
            )
            
            matrix_data.append(matrix_entry)
        
        return matrix_data
    
    async def export_matrix_to_csv(self, filepath: str) -> str:
        """Export traceability matrix to CSV for documentation"""
        matrix = await self.generate_full_matrix()
        
        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'Requirement ID', 'Title', 'Category', 'Status',
                'Linked Risks', 'Linked Designs', 'Linked Tests',
                'Verification Status'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for entry in matrix:
                writer.writerow({
                    'Requirement ID': entry.requirement_id,
                    'Title': entry.requirement_title,
                    'Category': entry.category,
                    'Status': entry.status,
                    'Linked Risks': ', '.join(entry.linked_risks),
                    'Linked Designs': ', '.join(entry.linked_designs),
                    'Linked Tests': ', '.join(entry.linked_tests),
                    'Verification Status': entry.verification_status
                })
        
        return filepath
    
    async def generate_srs_document(self, filepath: str) -> str:
        """
        Generate Software Requirements Specification
        IEC 62304 Section 5.2.6 - Document software requirements
        """
        requirements = await self.db.search_requirements()
        stats = await self.db.get_requirement_stats()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("# Software Requirements Specification (SRS)\n\n")
            f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("**Document Version:** 1.0\n\n")
            f.write("**IEC 62304 Class C Compliance**\n\n")
            f.write("---\n\n")
            
            f.write("## 1. Document Overview\n\n")
            f.write("This Software Requirements Specification (SRS) documents all software ")
            f.write("requirements for a Class C medical device software in compliance with ")
            f.write("IEC 62304:2006 + AMD1:2015.\n\n")
            
            f.write("## 2. Requirements Summary\n\n")
            f.write(f"- **Total Requirements:** {stats['total_requirements']}\n")
            f.write(f"- **Traceability Coverage:** {stats['traceability_coverage']}\n\n")
            
            f.write("### 2.1 Requirements by Status\n\n")
            for status, count in stats['by_status'].items():
                f.write(f"- {status.title()}: {count}\n")
            
            f.write("\n### 2.2 Requirements by Category\n\n")
            for category, count in stats['by_category'].items():
                f.write(f"- {category.title()}: {count}\n")
            
            f.write("\n---\n\n")
            f.write("## 3. Software Requirements\n\n")
            
            # Group by category
            categories = {}
            for req in requirements:
                cat = req.category.value
                if cat not in categories:
                    categories[cat] = []
                categories[cat].append(req)
            
            section_num = 3
            for cat, reqs in sorted(categories.items()):
                section_num += 1
                f.write(f"### 3.{section_num} {cat.title()} Requirements\n\n")
                
                for req in sorted(reqs, key=lambda x: x.id):
                    f.write(f"#### {req.id}: {req.title}\n\n")
                    f.write(f"**Description:** {req.description}\n\n")
                    f.write(f"**Priority:** {req.priority.value.title()}\n\n")
                    f.write(f"**Status:** {req.status.value.title()}\n\n")
                    f.write(f"**Safety Classification:** {req.safety_classification.value.upper()}\n\n")
                    
                    if req.rationale:
                        f.write(f"**Rationale:** {req.rationale}\n\n")
                    
                    if req.acceptance_criteria:
                        f.write(f"**Acceptance Criteria:** {req.acceptance_criteria}\n\n")
                    
                    # Get traceability
                    links = await self.db.get_traceability_links(req.id, "both")
                    if links:
                        f.write("**Traceability:**\n\n")
                        for link in links:
                            f.write(f"- {link.link_type.value}: {link.target_id}\n")
                        f.write("\n")
                    
                    f.write("---\n\n")
            
            f.write("\n## 4. Approval Signatures\n\n")
            f.write("| Role | Name | Signature | Date |\n")
            f.write("|------|------|-----------|------|\n")
            f.write("| Requirements Manager | | | |\n")
            f.write("| QA Manager | | | |\n")
            f.write("| Project Manager | | | |\n\n")
        
        return filepath