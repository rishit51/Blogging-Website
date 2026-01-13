from sqlalchemy.ext.asyncio import AsyncSession
from db_models.user import User
from dependency import get_current_user
from models.user import UserCreateBody,UserCreateResponse
from operations import add_user,get_user
from db_connection import get_db_session
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from security import authenticate_user,create_access_token


auth_service_roter = APIRouter()



@auth_service_roter.post('/register/user')
async def register(user:UserCreateBody,session:AsyncSession = Depends(get_db_session))->UserCreateResponse:
    user_id=await add_user(session,user.email,user.password,user.username)
    if user_id is None:
        raise HTTPException(status.HTTP_409_CONFLICT,detail='User with exisiting field exists')
    else:
        user_body=await get_user(session,user_id)
    
    return UserCreateResponse(
        message="User sucessfully created",
        user=user_body
    )


class Token(BaseModel):
    access_token: str
    token_type: str


@auth_service_roter.post("/token", response_model=Token)
async def get_user_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_db_session),
):
    # OAuth2 calls it "username", we treat it as email
    user = await authenticate_user(
        session,
        form_data.username,
        form_data.password,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }



@auth_service_roter.get("/me")
async def get_me(user:User=Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "avatar":user.avatar
    }
