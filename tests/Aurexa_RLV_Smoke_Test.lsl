// Optional in-world test. Put in your own object; enable experimental RLV first.
// Touch: restrict standing/flying for 10 seconds. Touch again: clear immediately.
integer active = FALSE;
default
{
    touch_start(integer count)
    {
        if (llDetectedKey(0) != llGetOwner()) return;
        if (active)
        {
            llOwnerSay("@clear");
            active = FALSE;
            llSetTimerEvent(0.0);
            llOwnerSay("Test restrictions cleared.");
        }
        else
        {
            llOwnerSay("@unsit=n,fly=n");
            active = TRUE;
            llSetTimerEvent(10.0);
            llOwnerSay("Ten-second test started. Me > RLV > Turn off & clear also releases it.");
        }
    }
    timer()
    {
        llOwnerSay("@clear");
        active = FALSE;
        llSetTimerEvent(0.0);
        llOwnerSay("Test restrictions cleared.");
    }
    on_rez(integer parameter) { llResetScript(); }
}
