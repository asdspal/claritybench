from pathlib import Path
from setuptools import setup, find_packages


ROOT = Path(__file__).resolve().parent


setup(
    name="claritybench",
    version="0.1.0",
    author="claritybench contributors",
    description="ClarityBench — AI evaluation framework and Claude skills for Clarity smart contracts",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "claritybench": [
            "skills/**/SKILL.md",
            "skills/**/*.md",
        ]
    },
    install_requires=[
        "anthropic>=0.40.0",
        "click>=8.0.0",
        "rich>=13.0.0",
    ],
    python_requires=">=3.9",
    entry_points={
        "console_scripts": [
            "claritybench=claritybench.main:cli",
        ]
    },
)

