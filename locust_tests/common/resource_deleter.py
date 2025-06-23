import logging

logger = logging.getLogger(__name__)


class ResourceDeleter:
    def __init__(self, client, headers: dict):
        self.client = client
        self.headers = headers
        self.to_delete = []

    def add(self, endpoint: str, obj, label: str = ""):
        if obj:
            self.to_delete.append(
                {
                    "url": f"{endpoint.rstrip('/')}/{obj.id}/",
                    "id": obj.id,
                    "label": label or endpoint.strip("/").capitalize(),
                }
            )

    def execute(self):
        for resource in self.to_delete:
            try:
                response = self.client.delete(resource["url"], headers=self.headers)
                response.raise_for_status()
                logger.info(f"Removed {resource['label']} id: {resource['id']}")
            except Exception as e:
                logger.error(
                    f"Failed to delete {resource['label']} {resource['id']}: {e}"
                )
