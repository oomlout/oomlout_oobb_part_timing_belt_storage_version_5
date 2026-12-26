"""Regenerate paired READMEs and taxonomy links from the published reel files."""
from catalogue import navigation, verify


def main():
    navigation()
    return verify()


if __name__ == "__main__":
    main()
