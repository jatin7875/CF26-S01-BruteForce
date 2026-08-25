from pydantic import BaseModel, Field


class PageParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(50, alias="pageSize", ge=1, le=200)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
