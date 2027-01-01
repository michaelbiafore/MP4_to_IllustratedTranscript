# -*- coding: utf-8 -*-
"""Build the portable reveal.js deck for the 3Blue1Brown AI-and-math video."""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _mp4fw_deck_common import b64img, slide, figure_slide, build_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "Input" / "20261016_190235_figs_filtered"
S = {p.name.split("_screen_")[1][:3]: p for p in SHOTS.glob("*.jpg")}


def shot(n):
    return b64img(S[f"{n:03d}"])


def big(num, label, cls="", sub=""):
    extra = f'\n        <p class="small center">{sub}</p>' if sub else ""
    return slide(f'        <div class="bignum {cls} center">{num}</div>\n'
                 f'        <h3 class="center">{label}</h3>{extra}', "center")


def quote(text, who=""):
    cite = f'\n        <p class="small">— {who}</p>' if who else ""
    return slide(f'        <div class="quote">{text}</div>{cite}')


SLIDES = [
    slide("""        <h1>There's Never Been a Better Time to Go Into Math</h1>
        <p class="subtitle">What survives if machines get better at every part of the job</p>
        <p class="authors">Grant Sanderson &middot; 3Blue1Brown</p>
        <p class="source">40 minutes &middot; 32 figures</p>""", "title"),

    figure_slide("", shot(1),
                 "A post soliciting questions, and a comment section full of students asking the same thing.",
                 "Where this started"),

    figure_slide("", shot(2),
                 "The comment the whole video is built around.", "The question"),

    quote("There has never been a better time to go into math, and never a better time to "
          "<strong>fund</strong> math &mdash; even in a future where machines do anything "
          "mathematicians can do, but better."),

    slide('        <h2 class="center">The method</h2>\n'
          '        <p class="center">List what mathematicians do.<br/>List why math is valuable.<br/>'
          'List where the money comes from.</p>\n'
          '        <p class="center small">Then assume machines beat humans at each row of the first list, '
          'and trace what happens to the other two.</p>', "center"),

    figure_slide("", shot(3),
                 "Proving theorems is very far from everything.", "The framing quote"),

    figure_slide("", shot(4),
                 "A circle and a triangle restated as equations &mdash; deciding what is even worth asking.",
                 "Asking questions"),

    figure_slide("", shot(5),
                 "Galois to group theory; Grothendieck to the machinery that followed him.", "Theory building"),

    figure_slide("", shot(6),
                 "Not climbing down one mountain and up the next &mdash; raising a sea you can sail across.",
                 "The rising sea"),

    figure_slide("", shot(7), "Column one.", "What mathematicians do"),

    figure_slide("", shot(8),
                 "Cubics in the 1500s, taking the square root of a negative seriously, and centuries later "
                 "quantum mechanics.", "Applications run deep and late"),

    figure_slide("", shot(9),
                 "Fermat's Last Theorem, and the algebraic geometry that grew out of attacking it &mdash; "
                 "which turned up later in cryptography.", "One object, many connections"),

    figure_slide("", shot(10), "Column two.", "Why math is valuable"),

    figure_slide("", shot(11),
                 "Anybody who takes linear algebra starts speaking a little differently for the rest of their life.",
                 "Transferable, allegedly"),

    figure_slide("", shot(12),
                 "The spine of the argument.", "The full framework", img_style="max-height:80vh"),

    quote("Teaching is the biggest source of funding &mdash; peculiar to math, because the research is "
          "cheap and the student throughput is broad."),

    figure_slide("", shot(13),
                 "In practice nearly the whole funding column is justified by the applications row alone.",
                 "How the stacks connect"),

    figure_slide("", shot(14), "", "A proof machine"),

    figure_slide("", shot(15),
                 "Two years of interviews, in one picture.", "Position overrated, velocity not"),

    figure_slide("", shot(16),
                 "2023: bespoke, brute-force, and clearly not in the spirit of solving an olympiad problem.",
                 "AlphaGeometry"),

    figure_slide("", shot(17),
                 "Two years later, general models solve them by any reasonable definition of solve.",
                 "IMO 2025"),

    figure_slide("", shot(18), "", "The release that prompted the video"),

    quote("Four years ago these things couldn't even add numbers.", "Grant Sanderson"),

    quote("Nobody is saying any more that the problems whose solutions we're seeing were "
          "<strong>just low-hanging fruit</strong>."),

    slide('        <h2 class="center">So assume it</h2>\n'
          '        <p class="center">Machines are categorically better at generating proofs.</p>\n'
          '        <p class="center small">What happens to the value stack?</p>', "center"),

    figure_slide("", shot(20),
                 "Applications come from theory building, not from the proof. Public and private funding "
                 "stay rational &mdash; mathematicians are simply more leveraged.", "Almost nothing moves"),

    figure_slide("", shot(19),
                 "Sometimes a theorem's statement alone is useful &mdash; if you want a nowhere-zero magnetic "
                 "field, not on a sphere. Grant finds the examples a stretch.", "The exception that proves it"),

    quote("Machines can lift heavier weights than you. That does not negate the value you get "
          "out of lifting those heavy weights.", "on problem-solving muscles"),

    figure_slide("", shot(21),
                 "This row always requires that you, the human, are the one doing it.",
                 "The gym argument"),

    figure_slide("", shot(22),
                 "Constantin Kogler, on posing his field's major problem to the models for a year.",
                 "The other side of the split"),

    quote("First I felt incredible excitement &mdash; about the math, about the power, about the truths "
          "I would learn. And then I thought about the math, and that made me sleep less.",
          "Constantin Kogler"),

    quote("More negativity online, more joy in person. That is not unique to AI and math &mdash; "
          "that's just the nature of discourse today."),

    figure_slide("", shot(23), "", "Proof as raw data"),

    quote("For so much of the history of math we have used <strong>proof as the proxy for "
          "understanding</strong>. At this point it should be treated like numerical calculation: "
          "raw data that feeds theory building, not the end in itself."),

    quote("I do not care about the forced blow-up for Navier&ndash;Stokes. If somebody understands the "
          "ideas and flowers them into a coherent theory, <strong>give them the Millennium Prize</strong>. "
          "The proof is just data. It's like giving me more digits of pi."),

    figure_slide("", shot(24),
                 "Writing, speaking and outreach as a column of their own.", "The framework extended"),

    figure_slide("", shot(25), "", "A conjecture machine"),

    figure_slide("", shot(26),
                 "Whatever happens to proofs, the first column still feeds problem-solving muscles, "
                 "aesthetic joy and teaching.", "What survives"),

    figure_slide("", shot(27), "", "Anything you can do I can do better"),

    figure_slide("", shot(28), "", "Public funding to a blob of compute"),

    figure_slide("", shot(29), "", "Private foundations to a blob of compute"),

    quote("Something is lost here. For so long there was a tight coupling between advancing human "
          "understanding and the downstream applications &mdash; and these are getting decoupled. "
          "<strong>Let's admit it, that would be a loss.</strong>"),

    figure_slide("", shot(30),
                 "Most of the money was always here, and it is the least exposed.", "Teaching"),

    quote("Education is not rate-limited by the clarity of explanation. "
          "It's rate-limited by <strong>motivation</strong>.", "why teaching is the safest position"),

    figure_slide("", shot(31),
                 "His column moved from the back of Scientific American to the front, because people "
                 "were subscribing for it.", "Martin Gardner"),

    figure_slide("", shot(32),
                 "The question Grant leaves for departments.", "Hiring and tenure"),

    slide('        <h2 class="center">Why now is the best time to enter</h2>\n'
          '        <p class="center">Not because AI unlocks new math.</p>\n'
          '        <p class="center">Because the community knows it has to change, and is short of examples &mdash; '
          'so a new entrant can shape what it becomes.</p>', "center"),

    slide("""        <h2 class="center">What to do tomorrow</h2>
        <div class="grid3">
          <div><h3>Give talks</h3><p class="small">Measurement shifts toward oral presentation. Get
          really good at it, and make it a regular part of how you practice math.</p></div>
          <div><h3>Lean into your own passion</h3><p class="small">Theory building, or math by humans
          for humans &mdash; plant a flag and define what that thesis looks like.</p></div>
          <div><h3>Go on a long walk</h3><p class="small">With someone in your program. Work out what
          each of you actually loves about math, and which part of the value stack you want to serve.</p></div>
        </div>""", "center"),

    quote("The community has never been more open-minded, and they'll be listening to what you have to say."),
]

if __name__ == "__main__":
    out = ROOT / "Output" / "Slides" / f"Never_Been_A_Better_Time_For_Math_{len(SLIDES)}_SLIDES.html"
    build_html("There's Never Been a Better Time to Go Into Math", SLIDES,
               "3Blue1Brown &middot; Grant Sanderson", out)
