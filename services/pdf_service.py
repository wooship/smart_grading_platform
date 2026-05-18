import os
import logging
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import inch

logger = logging.getLogger(__name__)

# Register Chinese Font
FONT_NAME = 'STHeiti'
FONT_PATH = '/System/Library/Fonts/STHeiti Light.ttc'

try:
    # Try to register the font. Index 0 is usually the first font in the collection.
    pdfmetrics.registerFont(TTFont(FONT_NAME, FONT_PATH, subfontIndex=0))
    CHINESE_FONT_AVAILABLE = True
except Exception as e:
    logger.warning(f"Could not register Chinese font {FONT_PATH}: {e}. PDF may not display Chinese correctly.")
    CHINESE_FONT_AVAILABLE = False
    # Fallback to standard font (will not show Chinese)
    FONT_NAME = 'Helvetica'

def generate_pdf_report(exam_id, results, output_path, base_dir):
    """
    Generates a PDF report for the exam.
    
    Args:
        exam_id (int): Exam ID.
        results (list): List of result dictionaries (from grading_results.json).
        output_path (str): File path to save the PDF.
        base_dir (str): Base directory to resolve relative image paths (usually app root).
    """
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=18)
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontName=FONT_NAME,
        fontSize=24,
        leading=30,
        alignment=1, # Center
        spaceAfter=30
    )
    
    heading_style = ParagraphStyle(
        'Heading',
        parent=styles['Heading2'],
        fontName=FONT_NAME,
        fontSize=18,
        leading=22,
        spaceBefore=20,
        spaceAfter=10
    )
    
    normal_style = ParagraphStyle(
        'NormalData',
        parent=styles['Normal'],
        fontName=FONT_NAME,
        fontSize=12,
        leading=16
    )

    bold_style = ParagraphStyle(
        'BoldData',
        parent=styles['Normal'],
        fontName=FONT_NAME,
        fontSize=12,
        leading=16,
        textColor=colors.black
    )

    # 1. Title
    story.append(Paragraph(f"批改报告 (Exam #{exam_id})", title_style))
    story.append(Spacer(1, 12))
    
    # 2. Summary
    total_score = 0
    total_max_score = 0
    
    for r in results:
        try:
            total_score += float(r.get('score', 0) or 0)
            total_max_score += float(r.get('max_score', 0) or 0)
        except:
            pass
            
    summary_data = [
        ['总分', f"{total_score} / {total_max_score}"],
        ['题目数量', str(len(results))],
    ]
    
    summary_table = Table(summary_data, colWidths=[2*inch, 3*inch])
    summary_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
        ('FONTSIZE', (0, 0), (-1, -1), 14),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('PADDING', (0, 0), (-1, -1), 12),
    ]))
    
    story.append(Paragraph("成绩汇总", heading_style))
    story.append(summary_table)
    story.append(Spacer(1, 24))
    story.append(PageBreak())

    # 3. Detailed Results
    story.append(Paragraph("题目详情", heading_style))
    
    for r in results:
        q_num = r.get('question_index', '?')
        score = r.get('score', 0)
        max_score = r.get('max_score', 0)
        feedback = r.get('feedback', '')
        
        # Header for Question
        story.append(Paragraph(f"题目 {q_num}", heading_style))
        
        # Image
        image_rel_path = r.get('image_path')
        if image_rel_path:
            # Clean path: remove leading slash if present
            if image_rel_path.startswith('/'):
                image_rel_path = image_rel_path[1:]
            
            full_img_path = os.path.join(base_dir, image_rel_path)
            
            if os.path.exists(full_img_path):
                try:
                    # Resize image to fit width (approx 6 inches) or height (max page height)
                    img = RLImage(full_img_path)
                    
                    # Available page width/height (approximate, taking margins into account)
                    # A4 is 595 x 842 points. Margins: left/right=72, top=72, bottom=18.
                    # Printable width = 595 - 72 - 72 = 451
                    # Printable height = 842 - 72 - 18 = 752
                    
                    max_width = 6 * inch  # ~432 points
                    max_height = 9 * inch # ~648 points (leave some room for header/footer)
                    
                    img_width = img.imageWidth
                    img_height = img.imageHeight
                    aspect = img_height / float(img_width)
                    
                    # 1. Determine natural scale (don't upscale small images)
                    # ReportLab treats dimensions in points (1/72 inch). 
                    # High-res scans might have huge pixel counts (e.g. 2000px wide).
                    # Small crops might be tiny (e.g. 300px wide).
                    
                    # We define a "target" width that is at most the page width, 
                    # but also not significantly larger than the image's actual pixel width
                    # to prevent pixelation of small crops.
                    
                    # Convert pixels to points (assuming ~100 DPI for "natural" look on PDF)
                    # This is heuristic.
                    natural_width = img.imageWidth * (72 / 96.0) 
                    
                    if natural_width > max_width:
                        # Downscale large images to fit page
                        new_width = max_width
                    else:
                        # Keep small images at "natural" size (or slightly larger if very small?)
                        # Let's use natural size to avoid "too large" look.
                        new_width = natural_width
                        
                    new_height = new_width * aspect
                    
                    # 2. If height exceeds max height, scale down further
                    if new_height > max_height:
                        new_height = max_height
                        new_width = new_height / aspect
                    
                    img.drawHeight = new_height
                    img.drawWidth = new_width
                    story.append(img)
                except Exception as e:
                    logger.error(f"Error loading image {full_img_path}: {e}")
                    story.append(Paragraph(f"[Image Error: {e}]", normal_style))
            else:
                story.append(Paragraph(f"[Image Not Found: {full_img_path}]", normal_style))
        
        story.append(Spacer(1, 12))
        
        # Score and Feedback
        standard_answer = r.get('standard_answer', '无')
        details_data = [
            [Paragraph('<b>得分:</b>', bold_style), Paragraph(f"{score} / {max_score}", normal_style)],
            [Paragraph('<b>标准答案:</b>', bold_style), Paragraph(standard_answer, normal_style)],
            [Paragraph('<b>评语:</b>', bold_style), Paragraph(feedback or "无", normal_style)]
        ]
        
        details_table = Table(details_data, colWidths=[1*inch, 5*inch])
        details_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(details_table)
        story.append(Spacer(1, 24))
        # Optional: PageBreak after every few questions or just let it flow?
        # Let it flow.

    # Build PDF
    try:
        doc.build(story)
        logger.info(f"PDF Report generated at {output_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to build PDF: {e}")
        return False
