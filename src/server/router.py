from .resources.resource import Resource, TemperatureResource


class Router:
    def __init__(self) -> None:
        self._routes: dict[str, Resource] = {}

        self.add(TemperatureResource.path, TemperatureResource())

    def add(self, path: str, resource: Resource) -> None:
        self._routes[path] = resource

    def resolve(self, path: str) -> Resource | None:
        return self._routes.get(path, None)
