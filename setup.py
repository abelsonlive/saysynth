from setuptools import setup, find_packages


config = {
    "name": "saygen",
    "version": "0.0.1",
    "packages": find_packages(),
    "install_requires": [
        'python-slugify',
        'click'
    ],
    "author": "Brian Abelson",
    "author_email": "hey@gltd.email",
    "description": "A soundfont generator for say",
    "url": "http://globally.ltd",
    "entry_points": {"console_scripts": ["say-gen=saygen:cli"]},
}

setup(**config)
