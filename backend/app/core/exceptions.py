from fastapi import HTTPException, status


def not_found(entity: str, identifier: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{entity} {identifier} was not found")
