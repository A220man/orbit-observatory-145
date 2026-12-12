from setuptools import setup, find_packages
setup(
    name="orbit-observatory-145",
    version="0.1.0",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "orbit-observatory-145=orbit_observatory.cli:main",
        ],
    },
)
