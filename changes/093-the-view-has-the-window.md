# 093 The view has the window

Tier: medium. 28 December 2026. Specs 005-views-and-layout (V-58 to V-60 added; V-02, V-44, V-50, V-51, V-53 and V-54
modified), 011-hosted-and-published-views (H-05 modified) and 008-editing (where a draft's download stands). Released as
0.41.0.

## Scope

**Problem.** The owner said on 28 December 2026 that the drawing was hard to scroll and that menus and headings took too much
of the page, and asked for the view as large as possible with everything else behind menus. Measured on a window of 1440 by
800 pixels, the drawing had 24 per cent of it. A turn of the wheel zoomed the drawing or scrolled the page, depending on
where the pointer was, and nothing showed how much of a drawing was out of sight.

**Hypothesis.** If one bar holds the source, the search and four buttons, and the drawing answers to scrolling as a page
does, then the drawing has nine tenths of the window or more and a person reaches any part of it without learning anything.

**Would be wrong if**: the drawing had less than 93 per cent of a laptop's window or 88 of a phone's; opening a panel moved
the view; an action could no longer be reached by keyboard; a turn of the wheel zoomed; a drawing could be lost out of sight;
or something waiting for the person were hidden with nothing to say so.

**Builds on**: changes 053 (the menu of actions), 062 and 064 (the diagram's zoom), 082 (the view ends at the window's
foot). It replaces the decision of change 059 that Build your own is in sight without opening anything: it is now in the menu.

## Oracle

`tests/browser/space.cjs`, judged by `tests/test_space.py`, at three sizes of window. The planted defect is a heading of 300
pixels put back above the view, which takes the drawing below its floor. The check of the live site holds a release from 0.41.0 to nine
tenths of its window. The other browser tests now open a panel before using what is in it, through `tests/browser/bar.cjs`.

## Specify

V-58 (the view has the window), V-59 (scrolling, pinching and scroll bars) and V-60 (the details only while wanted), with
their register rows and evidence.

## Ship

`client/src/menus.ts` (the bar's panels) and `client/src/gestures.ts` (scrolling, pinching, dragging, keys and scroll bars,
shared by the diagram and the map). The masthead, the title, the rows of buttons and the actions became one bar. The drawing now has
94 per cent of a 1440 by 800 window, 92 or more of a 1024 by 700 one, and 89 of a phone's. What waits for the person is said on
the button that hides it: proposals to review, a change to submit, or a draft that is not kept.

Lessons: each part of the page had been added above the view for a good reason of its own, and no check
held what they came to together, so the view shrank a little with every change. The share of the window is now a requirement
with a floor. And the check of the live site waited for the details to be in sight, which tied it to one layout; it now reads
from the page which layout it has.

**Verdict.** Read on 30 December 2026; released as 0.41.0 at 16:36 UTC on 28 December. The hypothesis held for the
space, and none of the things that would have shown the change wrong was seen. The release's 579 tests passed, the 9
tests of `tests/test_space.py` pass again on the main branch at 0.48.0, and on 29 December the check of the hosted
page measured the view at 95 per cent of its window, on release 0.46.0. That a person reaches any part of a drawing
without learning anything is held by tests of the wheel, the keys and the scroll bars; no person new to the page has
been watched.
