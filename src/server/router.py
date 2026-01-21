from .resources.resource import Resource, TemperatureResource


class Router:
    """
    Router class for managing request's mapping to resources.
    """

    def __init__(self) -> None:
        """
        Initializes the router and registers default resources.
        """
        self._routes: dict[str, Resource] = {}

        self.add(TemperatureResource.path, TemperatureResource())

    def add(self, path: str, resource: Resource) -> None:
        """
        Adds a resource to the router at the specified path.
        """
        self._routes[path] = resource

    def resolve(self, path: str) -> Resource | None:
        """
        Resolves and returns the resource for the given path (or None if not found).
        """
        return self._routes.get(path, None)
