"""Destructive only to our own short-lived synthetic process fixtures."""
import time

from . import continuous, evidence as e, handoff as h

CASE = ("interrupt",16,2,50,1201,"steady","pace")
CONFIG = "3-0-0-0"


def interrupt(role, phase, resume):
    with h.session(CASE,30) as s:
        s.control(role, "-", code=76, stale=True)
        for who in h.ROLES:
            s.start(who,phase if who == role else "pace",fixture=CONFIG)
        if phase in ("corrupt","bad-ref"):
            e.require(s.children["reader"].wait(s.left()) == (77 if phase=="corrupt" else 79))
        else:
            s.marker(role,"park "+phase)
            s.control(role,"pace",CONFIG,code=76)
            s.control("seal",code=76)
            if not resume:
                s.terminate(role)
        s.control("retire")
        if resume:
            child = s.children[role]
            child.communicate(input=b"go\n", timeout=s.left())
            e.require(child.returncode == 76)
        s.reap()
        final = s.control("retire")
        e.require(s.control("retire") == final)
        for action in (*h.ROLES,"seal"):
            s.control(action,"pace",CONFIG,code=76)
        print(role,phase,"late" if resume else "death",final.strip(),flush=True)


def check():
    for role, phases in (("writer",("before","reserved","copy","copied","published")),
                         ("reader",("reading","compare","release","ack"))):
        for phase in phases:
            for resume in (False,True):
                interrupt(role,phase,resume)
    for fault in ("corrupt","bad-ref"):
        interrupt("writer",fault,False)
    with h.session(CASE,30) as s:
        s.start("writer","pace",fixture=CONFIG)
        s.start("reader","pace",fixture="2-0-0-0")
        # Either role may arrive first. The incompatible peer cannot join.
        while all(child.poll() is None for child in s.children.values()):
            s.left()
            time.sleep(.005)
        s.control("retire")
        e.require(all(c.wait(s.left()) == 76 for c in s.children.values()))
        s.control("seal",code=76)
    continuous.collision()
    print("profile mismatch and original wrap collision rejected")


if __name__ == "__main__":
    check()
