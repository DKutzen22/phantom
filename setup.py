from setuptools import find_packages, setup

setup(
    name="phantom-pipeline",
    use_scm_version=True,
    setup_requires=["setuptools_scm"],
    packages=find_packages(include=["UI", "UI.*", "workflow", "workflow.*"]),
    package_data={
        "": ["workflow/**/*", "workflow/**/.*"],
    },
    include_package_data=True,
    entry_points={
        "console_scripts": [
            "phantom=UI.cli:main",
        ],
    },
)
