from pydantic import BaseModel, ConfigDict, Field


def alias_generator(field_name: str) -> str:
    return "version_id" if field_name == "VER_ID" else field_name.lower()


class AppendVersionExcelModel(BaseModel):
    model_config = ConfigDict(alias_generator=alias_generator, populate_by_name=True)

    VER_ID: str = Field(..., max_length=10)
    JOB_ID: str | None = Field(None, max_length=100)
    FIRM: str | None = Field(None, max_length=100)
    IMB_SEQ: str | None = Field(None, max_length=100)
    IMB_SRVC_TYPE: str | None = Field(None, max_length=100)
    IMB_MID: str | None = Field(None, max_length=100)
    MSG1: str | None = Field(None, max_length=100)
    MSG2: str | None = Field(None, max_length=100)
    MSG3: str | None = Field(None, max_length=100)
    MSG4: str | None = Field(None, max_length=100)
    MSG5: str | None = Field(None, max_length=100)
    MSG6: str | None = Field(None, max_length=100)
    MSG7: str | None = Field(None, max_length=100)
    MSG8: str | None = Field(None, max_length=100)
