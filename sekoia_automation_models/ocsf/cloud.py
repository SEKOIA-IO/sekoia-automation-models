from pydantic import BaseModel

from sekoia_automation_models.ocsf.organization import Organization
from sekoia_automation_models.ocsf.user import Account


class Cloud(BaseModel):
    """
    Cloud model represents the cloud environment of an event: provider, account, region.
    https://schema.ocsf.io/1.5.0/objects/cloud
    """

    provider: str
    account: Account | None = None
    cloud_partition: str | None = None
    org: Organization | None = None
    project_uid: str | None = None
    region: str | None = None
    zone: str | None = None
