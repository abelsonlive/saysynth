from setuptools import setup, find_packages


config = {
    "name": "saymidi",
    "version": "0.0.1",
    "packages": find_packages(),
    "install_requires": ["click", "mido", "midi-utils"],
    "author": "Brian Abelson",
    "author_email": "hey@gltd.email",
    "description": "A soundfont generator for say",
    "url": "http://globally.ltd",
    "entry_points": {
        "console_scripts": ["saymidi=saymidi.cli.main:cli", "sm=saymidi.cli.main:cli"]
    },
}

setup(**config)
