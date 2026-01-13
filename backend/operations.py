from sqlalchemy.ext.asyncio import AsyncSession
# from database import Ticket
from sqlalchemy import select,update,delete
from passlib.context import CryptContext
from db_models.user import User,Post
from sqlalchemy.exc import IntegrityError

pwd_context =CryptContext(
    schemes=['bcrypt'],deprecated='auto'
)

async def add_user(session:AsyncSession,email:str,password:str,username:str|None)->int | None:
    hashed_pwd = pwd_context.hash(password)
    user = User(email=email,hashed_password=hashed_pwd,username=username)
    try:
        session.add(user)
        await session.flush()
        return user.id
    except IntegrityError:
        return None
    
async def get_user(
    session: AsyncSession,
    user_id: int,
) -> User | None:
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalars().first()

async def get_user_by_email(
    session: AsyncSession,
    email: str,
) -> User | None:
    result = await session.execute(
        select(User).where(User.email == email)
    )
    return result.scalars().first()


async def add_post(
    session: AsyncSession,
    user: User,
    title: str,
    content: str | None = None,
    published: bool = False,
) -> int | None:
    post = Post(
        title=title,
        content=content,
        published=published,
        author_id=user.id,
    )

    try:
    
        session.add(post)
        await session.flush()  # ensures post.id is populated
    
    except Exception as e:
        print("Error while creating post:", e)
        return None 
    return post.id

async def get_post_by_id(session:AsyncSession,post_id:int)->Post|None:
    query = select(Post).where(Post.id==post_id)
    result = await session.execute(query)
    post = result.scalars().first()
    
    return post


