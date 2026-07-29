from setuptools import find_packages, setup

setup(
    name='phantom',
    version='0.1',

    packages=find_packages(include=['UI', 'UI.*', 'workflows', 'workflows.*']),
    entry_points={
        'console_scripts': [
            'phantom=UI.cli:main'
        ]
    }
)