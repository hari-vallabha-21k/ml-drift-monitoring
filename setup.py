from setuptools import setup, find_packages

with open("GITHUB_README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="modelguard",
    version="1.0.0",
    author="ModelGuard Contributors",
    description="Production-grade ML model drift detection and monitoring system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/modelguard",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.10",
    install_requires=[
        "scikit-learn>=1.0.0",
        "pandas>=2.0.0",
        "numpy>=1.24.0",
        "scipy>=1.10.0",
        "plotly>=5.17.0",
        "streamlit>=1.28.0",
        "python-dateutil>=2.8.2",
        "pyarrow>=14.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
        ],
    },
)
