namespace Demo;

public static class BillingEndpoints
{
    public static void Map(WebApplication app)
    {
        // Registers GET /orders; OrdersEndpoints.cs also registers it, triggering DUPLICATE_ROUTE.
        app.MapGet("/orders", ListBillingOrders).WithTags("Billing");
    }

    private static string ListBillingOrders() => "billing-orders";
}
