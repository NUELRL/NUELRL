#!/usr/bin/env python3
"""16:9 terminal dashboard: animated GIF (1920x1080) and a 4K still PNG."""
from PIL import Image, ImageDraw
from generate_ascii import BG, font, render, save_gif

ORANGE, WHITE, BLUE = (214, 157, 86), (230, 237, 243), (145, 196, 240)
DIM, LINE = (86, 98, 115), (48, 57, 70)

LEFT = [
    ("IDENTITY", [("Name", "Emmanuel Nneji"), ("Alias", "Nuel"), ("OS", "Windows 11"),
                  ("Location", "Nigeria"), ("Education", "B.Sc. Computer Science"),
                  ("Status", "Undergraduate")]),
    ("TECHNICAL PROFILE", [("Role", "Full-Stack Developer"),
                           "Focus:", "  Cloud Engineering, DevOps & SRE",
                           "Career Direction:", "  Cloud / Platform Engineering",
                           "Currently:", "  Building scalable systems"]),
    ("LANGUAGES.PROGRAMMING", ["Python, JavaScript, TypeScript, Shell"]),
    ("LANGUAGES.WEB", ["HTML, CSS, React, Node.js"]),
    ("CLOUD & INFRASTRUCTURE", ["AWS, Google Cloud Platform",
                                "Terraform, Kubernetes*, Ansible*",
                                "Docker, Linux, Cloud Networking"]),
    ("TOOLS & TECHNOLOGIES", ["Git, GitHub, Prometheus, Grafana",
                              "Supabase, MySQL, Nginx"]),
]
RIGHT = [
    ("CURRENTLY EXPLORING", ["Cloud Architecture", "Infrastructure as Code",
                             "DevOps Engineering", "Site Reliability Engineering",
                             "Kubernetes & Container Orchestration",
                             "Configuration Management with Ansible",
                             "Data Structures & Algorithms", "System Design"]),
    ("PROJECTS.ENGINEERING", [
        "> Linux Threat Monitoring System",
        "    Prometheus + Grafana monitoring",
        "    Slack alerts, systemd automation",
        "> GCP Multi-Tier Cloud Infrastructure",
        "    Custom VPC, Cloud NAT, load balancing",
        "    Managed instance groups, Cloud SQL",
        "> Terraform GCP Infrastructure Automation",
        "    IaC, repeatable cloud deployments",
        "- Full-Stack Web Applications",
        "- Automated Infrastructure & Deployment"]),
    ("INTERESTS", ["Problem Solving, Software Engineering",
                   "Cloud Architecture, System Design",
                   "Business & Entrepreneurship",
                   "Continuous Learning"]),
]


def panel(s):
    W, H = 1920 * s, 1080 * s
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    f, fb, big = font(17 * s), font(16 * s), font(30 * s)

    def text(x, y, t, col, fnt=f):
        d.text((x * s, y * s), t, font=fnt, fill=col, anchor="lm")

    def rule(x0, y0, x1, y1):
        d.line((x0 * s, y0 * s, x1 * s, y1 * s), fill=LINE, width=s)

    d.rounded_rectangle((12 * s, 12 * s, W - 12 * s, H - 12 * s), 14 * s, outline=LINE, width=s)
    rule(12, 58, 1908, 58)
    for i, c in enumerate([(236, 106, 94), (244, 191, 79), (97, 197, 84)]):
        d.ellipse([v * s for v in (30 + 24 * i, 29, 43 + 24 * i, 42)], fill=c)
    text(120, 36, "nuel@developer: ~$ neofetch --animate", DIM)
    rule(826, 58, 826, 1068)

    text(856, 96, "nuel@developer", ORANGE, big)
    text(856, 130, "-" * 100, DIM)

    def column(x, sections, width):
        y = 164
        for title, rows in sections:
            text(x, y, title, ORANGE, fb)
            end = x + d.textlength(title, font=fb) / s + 12
            rule(end, y, x + width, y)
            y += 28
            for row in rows:
                if isinstance(row, tuple):
                    k, v = row
                    text(x, y, k, ORANGE)
                    text(x + 11 * len(k), y, "." * (12 - len(k)), DIM)
                    text(x + 132, y, v, WHITE)
                else:
                    col = BLUE
                    if row.startswith(("> ", "Focus", "Career", "Currently:")):
                        col = ORANGE if not row.startswith(">") else WHITE
                    text(x, y, row, col)
                y += 24
            y += 14
        return y

    a = column(856, LEFT, 476)
    b = column(1374, RIGHT, 506)
    assert max(a, b) < 990, (a, b)
    text(856, a + 2, "* also actively exploring", DIM, fb)

    rule(856, 998, 1880, 998)
    text(856, 1022, "Email", ORANGE);    text(966, 1022, "nuelnneji335@gmail.com", WHITE)
    text(1374, 1022, "GitHub", ORANGE);  text(1462, 1022, "github.com/NUELRL", WHITE)
    text(856, 1048, "LinkedIn", ORANGE); text(966, 1048, "linkedin.com/in/emmanuel-nneji", WHITE)
    return im


def compose(scale):
    base = panel(scale)
    out = []
    for fr in render("assets/photo.png", scale):
        im = base.copy()
        im.paste(fr, ((826 * scale - fr.width) // 2 + 6 * scale, 72 * scale))
        out.append(im)
    return out


if __name__ == "__main__":
    save_gif(compose(1), "assets/dashboard.gif")
    compose(2)[0].save("assets/dashboard-4k.png", optimize=True)
