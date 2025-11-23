"""
QR code generator for embedding PDF report URLs.
Creates scannable QR codes that link to inspection reports.
"""

import os
from typing import Optional
import qrcode
from io import BytesIO
from PIL import Image
import logging

logger = logging.getLogger(__name__)


def generate_qr_code(
    url: str,
    output_path: Optional[str] = None,
    size: int = 300,
    border: int = 2,
    error_correction: str = 'H'
) -> bytes:
    """
    Generate QR code for given URL.
    
    Args:
        url: URL to encode in QR code
        output_path: Optional path to save QR code image
        size: QR code size in pixels (box_size * modules + border)
        border: Border size in modules
        error_correction: Error correction level ('L', 'M', 'Q', 'H')
        
    Returns:
        QR code image as bytes (PNG format)
    """
    # Map error correction string to qrcode constant
    error_map = {
        'L': qrcode.constants.ERROR_CORRECT_L,
        'M': qrcode.constants.ERROR_CORRECT_M,
        'Q': qrcode.constants.ERROR_CORRECT_Q,
        'H': qrcode.constants.ERROR_CORRECT_H,
    }
    
    error_correction_level = error_map.get(error_correction, qrcode.constants.ERROR_CORRECT_H)
    
    # Create QR code
    qr = qrcode.QRCode(
        version=None,  # Auto-detect version
        error_correction=error_correction_level,
        box_size=10,
        border=border,
    )
    
    qr.add_data(url)
    qr.make(fit=True)
    
    # Generate image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Resize to specified size
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    
    # Save to bytes
    byte_io = BytesIO()
    img.save(byte_io, format='PNG')
    qr_bytes = byte_io.getvalue()
    
    # Optionally save to file
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'wb') as f:
            f.write(qr_bytes)
        logger.info(f"QR code saved to {output_path}")
    
    return qr_bytes


def generate_qr_with_logo(
    url: str,
    logo_path: str,
    output_path: Optional[str] = None,
    size: int = 300,
    logo_size_ratio: float = 0.3
) -> bytes:
    """
    Generate QR code with embedded logo in center.
    
    Args:
        url: URL to encode
        logo_path: Path to logo image
        output_path: Optional output path
        size: QR code size
        logo_size_ratio: Logo size as ratio of QR code size
        
    Returns:
        QR code image bytes
    """
    # Generate base QR code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # High for logo overlay
        box_size=10,
        border=2,
    )
    
    qr.add_data(url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    
    # Load and resize logo
    if os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path)
            logo_size = int(size * logo_size_ratio)
            logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            
            # Add white background to logo for better contrast
            logo_bg = Image.new('RGB', (logo_size, logo_size), 'white')
            if logo.mode == 'RGBA':
                logo_bg.paste(logo, (0, 0), logo)
            else:
                logo_bg.paste(logo, (0, 0))
            
            # Calculate position to center logo
            pos = ((size - logo_size) // 2, (size - logo_size) // 2)
            
            # Paste logo onto QR code
            img.paste(logo_bg, pos)
            
            logger.info(f"Added logo to QR code")
        except Exception as e:
            logger.warning(f"Failed to add logo to QR code: {e}")
    
    # Save to bytes
    byte_io = BytesIO()
    img.save(byte_io, format='PNG')
    qr_bytes = byte_io.getvalue()
    
    # Optionally save to file
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'wb') as f:
            f.write(qr_bytes)
        logger.info(f"QR code with logo saved to {output_path}")
    
    return qr_bytes


def generate_inspection_qr(
    pdf_url: str,
    job_id: str,
    output_dir: str = "./artifacts/qr_codes",
    with_logo: bool = False,
    logo_path: Optional[str] = None
) -> str:
    """
    Generate QR code for inspection PDF report.
    
    Args:
        pdf_url: URL to PDF report
        job_id: Job ID for filename
        output_dir: Output directory
        with_logo: Whether to include logo
        logo_path: Path to logo (if with_logo=True)
        
    Returns:
        Path to generated QR code
    """
    output_path = os.path.join(output_dir, f"{job_id}_qr.png")
    
    if with_logo and logo_path and os.path.exists(logo_path):
        generate_qr_with_logo(pdf_url, logo_path, output_path)
    else:
        generate_qr_code(pdf_url, output_path)
    
    return output_path
