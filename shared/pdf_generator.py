"""
PDF report generator for inspection results.
Creates professional, human-readable reports with images, heatmaps, and findings.
"""

import os
from datetime import datetime
from io import BytesIO
from typing import List, Optional, Dict, Any
from PIL import Image
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import logging

from shared.schemas import InspectionResponse, VerdictType, CheckStatus

logger = logging.getLogger(__name__)


class PDFReportGenerator:
    """Generate PDF inspection reports."""
    
    def __init__(
        self,
        company_name: str = "PROVAX Automotive Inspection",
        logo_path: Optional[str] = None
    ):
        """
        Initialize PDF generator.
        
        Args:
            company_name: Company name for header
            logo_path: Path to logo image (optional)
        """
        self.company_name = company_name
        self.logo_path = logo_path
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Create custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12,
            spaceBefore=12,
            borderPadding=5,
            backColor=colors.HexColor('#ecf0f1')
        ))
        
        self.styles.add(ParagraphStyle(
            name='Finding',
            parent=self.styles['Normal'],
            fontSize=11,
            spaceAfter=8,
            leftIndent=20
        ))
    
    def generate_report(
        self,
        inspection_result: InspectionResponse,
        output_path: str,
        image_paths: Optional[List[str]] = None,
        heatmap_path: Optional[str] = None
    ) -> str:
        """
        Generate PDF report from inspection results.
        
        Args:
            inspection_result: Inspection response data
            output_path: Output PDF file path
            image_paths: List of input image paths to include
            heatmap_path: Path to heatmap image (if applicable)
            
        Returns:
            Path to generated PDF
        """
        # Create directory if needed
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Build document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        story = []
        
        # Header
        story.extend(self._build_header(inspection_result))
        
        # Summary Section
        story.extend(self._build_summary(inspection_result))
        
        # Verdict Badge
        story.extend(self._build_verdict_section(inspection_result))
        
        # Details Section
        story.extend(self._build_details(inspection_result))
        
        # Findings
        if inspection_result.details.findings:
            story.extend(self._build_findings(inspection_result.details.findings))
        
        # Checklist (for interior module)
        if inspection_result.details.checks:
            story.extend(self._build_checklist(inspection_result.details.checks))
        
        # Segmentations (for structure/paint modules)
        if inspection_result.details.segmentations:
            story.extend(self._build_segmentations(inspection_result.details.segmentations))
        
        # Images
        if image_paths:
            story.extend(self._build_images_section(image_paths))
        
        # Heatmap
        if heatmap_path and os.path.exists(heatmap_path):
            story.extend(self._build_heatmap_section(heatmap_path))
        
        # Footer
        story.extend(self._build_footer(inspection_result))
        
        # Build PDF
        doc.build(story)
        logger.info(f"Generated PDF report: {output_path}")
        
        return output_path
    
    def _build_header(self, result: InspectionResponse) -> List:
        """Build report header."""
        elements = []
        
        # Logo (if available)
        if self.logo_path and os.path.exists(self.logo_path):
            logo = RLImage(self.logo_path, width=2*inch, height=0.8*inch)
            elements.append(logo)
            elements.append(Spacer(1, 0.2*inch))
        
        # Title
        title = Paragraph(
            f"{self.company_name}<br/>Inspection Report",
            self.styles['CustomTitle']
        )
        elements.append(title)
        elements.append(Spacer(1, 0.3*inch))
        
        # Metadata table
        metadata = [
            ['Job ID:', result.job_id],
            ['Module:', result.module.value.upper()],
            ['Vehicle ID:', result.vehicle_id or 'N/A'],
            ['Timestamp:', result.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')],
            ['Model Version:', result.model_version or 'N/A'],
        ]
        
        table = Table(metadata, colWidths=[2*inch, 3.5*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#7f8c8d')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#2c3e50')),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.4*inch))
        
        return elements
    
    def _build_summary(self, result: InspectionResponse) -> List:
        """Build summary section."""
        elements = []
        
        elements.append(Paragraph("Summary", self.styles['SectionHeader']))
        
        # Summary metrics
        summary_data = [
            ['Metric', 'Value'],
            ['Vehicle Integrity Score (VIS)', f"{result.summary.global_VIS:.1f} / 100"],
            ['Module Score', f"{result.summary.module_score:.1f} / 100"],
            ['Confidence', f"{result.summary.confidence * 100:.1f}%"],
        ]
        
        table = Table(summary_data, colWidths=[3*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))
        
        return elements
    
    def _build_verdict_section(self, result: InspectionResponse) -> List:
        """Build verdict badge."""
        elements = []
        
        verdict = result.summary.verdict.value.upper().replace('_', ' ')
        
        # Color coding
        color_map = {
            VerdictType.APPROVED: colors.HexColor('#27ae60'),
            VerdictType.NEEDS_REPAIR: colors.HexColor('#f39c12'),
            VerdictType.REPLACE: colors.HexColor('#e74c3c'),
            VerdictType.REVIEW: colors.HexColor('#3498db'),
        }
        
        verdict_color = color_map.get(result.summary.verdict, colors.grey)
        
        verdict_data = [[Paragraph(
            f"<b>VERDICT: {verdict}</b>",
            ParagraphStyle(
                'VerdictStyle',
                parent=self.styles['Normal'],
                fontSize=14,
                textColor=colors.white,
                alignment=TA_CENTER
            )
        )]]
        
        table = Table(verdict_data, colWidths=[5.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), verdict_color),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))
        
        return elements
    
    def _build_details(self, result: InspectionResponse) -> List:
        """Build module-specific details."""
        elements = []
        
        elements.append(Paragraph("Detailed Analysis", self.styles['SectionHeader']))
        
        # Module-specific details from extra field
        if result.details.extra:
            for key, value in result.details.extra.items():
                text = f"<b>{key.replace('_', ' ').title()}:</b> {value}"
                elements.append(Paragraph(text, self.styles['Normal']))
        
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_findings(self, findings: List) -> List:
        """Build findings section."""
        elements = []
        
        elements.append(Paragraph("Findings & Anomalies", self.styles['SectionHeader']))
        
        if not findings:
            elements.append(Paragraph("No anomalies detected.", self.styles['Normal']))
        else:
            for i, finding in enumerate(findings, 1):
                severity_color = {
                    'low': colors.HexColor('#95a5a6'),
                    'medium': colors.HexColor('#f39c12'),
                    'high': colors.HexColor('#e67e22'),
                    'critical': colors.HexColor('#e74c3c'),
                }.get(finding.severity.lower(), colors.grey)
                
                finding_text = f"""
                <b>{i}. [{finding.code}] {finding.desc}</b><br/>
                <font color="{severity_color.hexval()}">Severity: {finding.severity.upper()}</font> | 
                Confidence: {finding.confidence * 100:.1f}%
                """
                
                elements.append(Paragraph(finding_text, self.styles['Finding']))
        
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_checklist(self, checks: List) -> List:
        """Build checklist table."""
        elements = []
        
        elements.append(Paragraph("Functionality Checklist", self.styles['SectionHeader']))
        
        checklist_data = [['Item', 'Status', 'Notes']]
        
        for check in checks:
            status_symbol = {
                CheckStatus.OK: '✓',
                CheckStatus.FAULT: '✗',
                CheckStatus.MISSING: '?',
            }.get(check.status, '-')
            
            checklist_data.append([
                check.item,
                status_symbol,
                check.notes or '-'
            ])
        
        table = Table(checklist_data, colWidths=[2*inch, 1*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 1), (1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_segmentations(self, segmentations: List) -> List:
        """Build segmentation results."""
        elements = []
        
        elements.append(Paragraph("Detected Regions", self.styles['SectionHeader']))
        
        seg_data = [['Label', 'Confidence', 'Bounding Box']]
        
        for seg in segmentations[:10]:  # Limit to top 10
            bbox_str = f"[{seg.bbox[0]:.0f}, {seg.bbox[1]:.0f}, {seg.bbox[2]:.0f}, {seg.bbox[3]:.0f}]"
            seg_data.append([
                seg.label,
                f"{seg.score * 100:.1f}%",
                bbox_str
            ])
        
        table = Table(seg_data, colWidths=[2*inch, 1.5*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_images_section(self, image_paths: List[str]) -> List:
        """Add input images to report."""
        elements = []
        
        elements.append(PageBreak())
        elements.append(Paragraph("Input Images", self.styles['SectionHeader']))
        
        for img_path in image_paths[:3]:  # Limit to 3 images
            if os.path.exists(img_path):
                try:
                    img = RLImage(img_path, width=5*inch, height=3.5*inch, kind='proportional')
                    elements.append(img)
                    elements.append(Spacer(1, 0.2*inch))
                except Exception as e:
                    logger.warning(f"Failed to add image {img_path}: {e}")
        
        return elements
    
    def _build_heatmap_section(self, heatmap_path: str) -> List:
        """Add heatmap visualization."""
        elements = []
        
        elements.append(Paragraph("Anomaly Heatmap", self.styles['SectionHeader']))
        
        try:
            img = RLImage(heatmap_path, width=5*inch, height=3.5*inch, kind='proportional')
            elements.append(img)
            elements.append(Spacer(1, 0.2*inch))
        except Exception as e:
            logger.warning(f"Failed to add heatmap: {e}")
        
        return elements
    
    def _build_footer(self, result: InspectionResponse) -> List:
        """Build report footer."""
        elements = []
        
        elements.append(Spacer(1, 0.5*inch))
        
        footer_text = f"""
        <para alignment="center">
        <font size="8" color="#7f8c8d">
        This report was automatically generated by {self.company_name}<br/>
        Model Version: {result.model_version or 'N/A'} | 
        Git Commit: {result.git_commit or 'N/A'}<br/>
        Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}<br/>
        <b>For authorized use only. Contains proprietary algorithms.</b>
        </font>
        </para>
        """
        
        elements.append(Paragraph(footer_text, self.styles['Normal']))
        
        return elements


def generate_inspection_pdf(
    inspection_result: InspectionResponse,
    output_path: str,
    image_paths: Optional[List[str]] = None,
    heatmap_path: Optional[str] = None,
    company_name: str = "PROVAX Automotive Inspection"
) -> str:
    """
    Convenience function to generate PDF report.
    
    Args:
        inspection_result: Inspection response
        output_path: Output PDF path
        image_paths: Input images
        heatmap_path: Heatmap image path
        company_name: Company name
        
    Returns:
        Path to generated PDF
    """
    generator = PDFReportGenerator(company_name=company_name)
    return generator.generate_report(
        inspection_result,
        output_path,
        image_paths,
        heatmap_path
    )
