"""
Forced Alignment Evaluation Toolkit
====================================
Computes standard phonetic alignment quality metrics by comparing
an automatically aligned TextGrid against a human-annotated reference.

Metrics:
    - Boundary Displacement (mean, median, std, threshold percentages)
    - Intersection over Union (IoU) per segment
    - Phone Error Rate (PER) via Levenshtein edit distance

Based on evaluation methodology from:
    - McAuliffe et al. (2017) "Montreal Forced Aligner" (Interspeech)
    - Gonzalez et al. (2020) "Comparing the performance of forced aligners"
    - Kelley et al. (2023) "MAPS: Mason-Alberta Phonetic Segmenter"
"""

__version__ = "0.1.0"
