"""Verification boundary: claims become verified only through trusted executors."""
from .models import VerificationStatus, VerificationResult
from .gateway import VerificationGateway
__all__=["VerificationStatus","VerificationResult","VerificationGateway"]
