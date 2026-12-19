"""Build the two self-contained lab pages from local files with Python 3."""
import argparse
from base64 import b64encode
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE / "site"
BOARD = HERE / "dashboard"


def encoded(data):
    return b64encode(data).decode("ascii")


def render(folder, **values):
    html = (folder / "template.html").read_text(encoding="utf-8")
    for name, value in values.items():
        token = f"@@{name}@@"
        if token not in html:
            raise ValueError(f"{folder.name}: missing {token}")
        html = html.replace(token, value)
    if "@@" in html:
        raise ValueError(f"{folder.name}: incomplete template")
    return html.encode("utf-8")


def pages():
    logo = (HERE / "ubuntu.svg").read_text(encoding="utf-8").rstrip("\n")
    icon = encoded(logo.encode("utf-8"))
    site = render(
        SITE, ICON=icon, LOGO=logo,
        LICENSE=(SITE / "Ubuntu-Font-Licence.txt").read_text(encoding="utf-8").rstrip("\n"),
        DISPLAY=encoded((SITE / "display.woff2").read_bytes()),
        CODE=encoded((SITE / "code.woff2").read_bytes()),
        PHOTO=encoded((SITE / "ice.webp").read_bytes()),
    )

    def read(name):
        return (BOARD / name).read_text(encoding="utf-8")

    dashboard = render(
        BOARD, UBUNTU=logo, FAV=icon, FONT=read("fonts.css").rstrip("\n"),
        CSS=read("site.css") + read("adapt.css"),
        SCRIPT="\n".join(read(file) for file in ("shared.js", "visuals.js", "actions.js")),
    )
    return {"index.html": site, "dashboard.html": dashboard}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare to the checked-in HTML without writing files")
    args = parser.parse_args()
    failed = False
    for name, data in pages().items():
        path = HERE.parent / name
        if args.check:
            match = path.is_file() and path.read_bytes() == data
            print("OK" if match else "DIFF", name)
            failed |= not match
        else:
            path.write_bytes(data)
            print("Wrote", name)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
