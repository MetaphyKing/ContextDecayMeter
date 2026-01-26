#!/usr/bin/env python3
"""
Setup script for ContextDecayMeter.

Install:
    pip install -e .

Usage after install:
    contextdecaymeter analyze chat.json
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

setup(
    name="contextdecaymeter",
    version="1.0.0",
    author="ATLAS (Team Brain)",
    author_email="logan@metaphy.io",
    description="Measure context fidelity degradation in multi-agent AI systems",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/DonkRonk17/ContextDecayMeter",
    py_modules=["contextdecaymeter"],
    python_requires=">=3.8",
    install_requires=[],  # Zero dependencies!
    entry_points={
        "console_scripts": [
            "contextdecaymeter=contextdecaymeter:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Testing",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    keywords="context decay ai multi-agent coordination memory fidelity",
    project_urls={
        "Bug Reports": "https://github.com/DonkRonk17/ContextDecayMeter/issues",
        "Source": "https://github.com/DonkRonk17/ContextDecayMeter",
        "Documentation": "https://github.com/DonkRonk17/ContextDecayMeter#readme",
    },
)
