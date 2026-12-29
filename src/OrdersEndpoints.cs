using System.Diagnostics.CodeAnalysis;

namespace Demo;

public static class OrdersEndpoints
{
    [SuppressMessage("Design", "CA1031", Justification = "   ")]
    public static void Map(WebApplication app)
    {
        Console.WriteLine($"orders-mapped-{DateTime.Now}");
        app.MapGet("/orders", ListOrders).WithTags("Orders");
    }

    private static string ListOrders() => "orders";
}
