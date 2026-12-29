namespace Demo.Tests;

public static class ClockTests
{
    // Exempt from NO_DATETIME_NOW via rule-level excluding "**/Tests/**".
    public static DateTime Sample() => DateTime.Now;
}
