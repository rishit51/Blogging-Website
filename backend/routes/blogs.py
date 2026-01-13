from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload
from db_models.user import Follow, Post, PostTag, Tag,User
from dependency import get_current_user,get_db_session, optional_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from models.posts import CreatePostBody,UpdatePostBody
from operations import add_post,get_post_by_id
import boto3
from constants import PUBLIC_S3_BASE,PRIVATE_S3_BASE
import traceback

s3 = boto3.client(
    "s3",
    endpoint_url=PUBLIC_S3_BASE,
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin",
    region_name="us-east-1"
)

BUCKET = 'blog-media'
post_router = APIRouter(prefix="/api/v1/blog")

import re
import math

def create_snippet(html: str, length: int = 150) -> str:
    if not html:
        return ""
    plain = re.sub(r"<[^>]+>", "", html)
    return plain if len(plain) <= length else plain[:length] + "..."

def calculate_read_time(html: str) -> int:
    words = re.sub(r"<[^>]+>", "", html).strip().split()
    return max(1, math.ceil(len(words) / 225))

@post_router.get("/feed")
async def get_feed(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Users current user follows
    following_ids = (
        await session.execute(
            select(Follow.followingId)
            .where(Follow.followerId == current_user.id)
        )
    ).scalars().all()

    if not following_ids:
        return {"data": []}

    posts = (
        await session.execute(
            select(Post).options(
        selectinload(Post.author),
        selectinload(Post.tags).selectinload(PostTag.tag),
        selectinload(Post.claps),
        selectinload(Post.comments),
        selectinload(Post.bookmarks),
            )
            .where(
                Post.published.is_(True),
                Post.userId.in_(following_ids),
            )
            .order_by(Post.publishedAt.desc())
        )
    ).scalars().all()

    data = []
    for post in posts:
        data.append({
            "id": post.id,
            "title": post.title,
            "snippet": create_snippet(post.description),
            "createdAt": post.createdAt,
            "readTime": post.readTime,
            "imageUrl": post.imageUrl,
            "author": {
                "username": post.author.username,
                "displayName": post.author.displayName,
                "avatar": post.author.avatar,
            },
            "tags": [t.tag.name for t in post.tags],
            "clapCount": len(post.claps),
            "responseCount": len(post.comments),
            "bookmarkCount": len(post.bookmarks),
            "isClapped": any(c.userId == current_user.id for c in post.claps),
            "isBookmarked": any(b.userId == current_user.id for b in post.bookmarks),
        })

    return {"data": data}

@post_router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_post(
    body: CreatePostBody,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):  
    try:
        read_time = calculate_read_time(body.description)
        final_tag_ids = body.tagIds or []

        post = Post(
            title=body.title,
            description=body.description,
            imageUrl="",
            readTime=read_time,
            published=body.published,
            publishedAt=datetime.utcnow() if body.published else None,
            userId=current_user.id,
        )

        session.add(post)
        await session.flush()  # post.id available, still rollback-safe

        # -----------------------------------
        # Promote image from temp → posts
        # -----------------------------------
        print(body.imageTempKey)
        if body.imageTempKey:
            temp_key = body.imageTempKey

            if not temp_key.startswith("blog-images/temp/"):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid image key",
                )

            final_key = temp_key.replace(
                "blog-images/temp/",
                f"blog-images/posts/{post.id}/",
            )
            print('here 1')
            try:
                s3.copy_object(
                    Bucket=BUCKET,
                    CopySource={
                        "Bucket": BUCKET,
                        "Key": temp_key,
                    },
                    Key=final_key,
                )
                print('sucessful i guess ?')
            except Exception:

                await session.rollback()
                raise HTTPException(
                    status_code=500,
                    detail="Failed to process uploaded image",
                )

            post.imageUrl = f"{PRIVATE_S3_BASE}/{BUCKET}/{final_key}"

            # Best-effort cleanup (do NOT fail request)
            try:
                s3.delete_object(
                    Bucket=BUCKET,
                    Key=temp_key,
                )
            except Exception:
                pass

        # -----------------------------------
        # Attach tags
        # -----------------------------------
        if final_tag_ids:
            session.add_all(
                [
                    PostTag(postId=post.id, tagId=tag_id)
                    for tag_id in final_tag_ids
                ]
            )
        await session.commit()
        await session.refresh(post)
        
        return {
            "data": {
                "id": post.id,
            }
        }

    except Exception as e:
        print("EDIT_POST FAILED:", repr(e))
        traceback.print_exc()
        raise



@post_router.get("/allPosts")
async def get_all_posts(
    session: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(optional_current_user),
):
    posts = await session.execute(
    select(Post)
    .where(Post.published.is_(True))
    .order_by(Post.publishedAt.desc())
    .options(
        selectinload(Post.author),
        selectinload(Post.tags).selectinload(PostTag.tag),
        selectinload(Post.claps),
        selectinload(Post.comments),
        selectinload(Post.bookmarks),
    )
)

    posts = posts.scalars().all()
    formatted_posts = []

    for post in posts:
        formatted_posts.append(
            {
                "id": post.id,
                "title": post.title,
                "snippet": create_snippet(post.description),
                "createdAt": post.createdAt,
                "readTime": post.readTime,
                "imageUrl": post.imageUrl,
                "author": {
                    "username": post.author.username,
                    "displayName": post.author.displayName,
                    "avatar": post.author.avatar,
                },
                "tags": [pt.tag.name for pt in post.tags],
                "clapCount": len(post.claps),
                "responseCount": len(post.comments),
                "bookmarkCount": len(post.bookmarks),
                "isClapped": (
                    current_user
                    and any(c.userId == current_user.id for c in post.claps)
                ),
                "isBookmarked": (
                    current_user
                    and any(b.userId == current_user.id for b in post.bookmarks)
                ),
            }
        )

    return {"data": formatted_posts}



@post_router.get("/{post_id}")
async def get_post_by_id(
    post_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(optional_current_user),
):
    # Fetch post
    result = await session.execute(
        select(Post).options(
             selectinload(Post.author),
    selectinload(Post.tags).selectinload(PostTag.tag),
    selectinload(Post.claps),
    selectinload(Post.comments),
    selectinload(Post.bookmarks),
        )
        .where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # Authorization for unpublished posts
    if not post.published:
        if not current_user or post.userId != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

    formatted_post = {
        "id": post.id,
        "title": post.title,
        "description": post.description,
        "createdAt": post.createdAt,
        "publishedAt": post.publishedAt,
        "readTime": post.readTime,
        "imageUrl": post.imageUrl,
        "published": post.published,
        "userId": post.userId,
        "author": {
            "id": post.author.id,
            "username": post.author.username,
            "displayName": post.author.displayName,
            "avatar": post.author.avatar,
            "bio": post.author.bio,
        },
        "tags": [pt.tag.name for pt in post.tags],
        "clapCount": len(post.claps),
        "responseCount": len(post.comments),
        "bookmarkCount": len(post.bookmarks),
    }

    return {"data": formatted_post}


@post_router.put("/edit/{post_id}")
async def update_post_by_id(
    post_id: int,
    body: UpdatePostBody,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Fetch post owned by user
    result = await session.execute(
        select(Post).where(
            Post.id == post_id,
            Post.userId == current_user.id,
        )
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or you are not authorized",
        )

    was_published = post.published

    if body.title is not None:
        post.title = body.title

    if body.description is not None:
        post.description = body.description
        post.readTime = calculate_read_time(body.description)

    if body.imageTempKey:
        temp_key = body.imageTempKey

        if not temp_key.startswith("blog-images/temp/"):
            raise HTTPException(
                status_code=400,
                detail="Invalid image key",
            )

        final_key = temp_key.replace(
            "blog-images/temp/",
            f"blog-images/posts/{post.id}/",
        )
        print('here 1')
        try:
            s3.copy_object(
                Bucket=BUCKET,
                CopySource={
                    "Bucket": BUCKET,
                    "Key": temp_key,
                },
                Key=final_key,
            )
            print('sucessful i guess ?')
        except Exception:

            await session.rollback()
            raise HTTPException(
                status_code=500,
                detail="Failed to process uploaded image",
            )

        post.imageUrl = f"{PRIVATE_S3_BASE}/{BUCKET}/{final_key}"

    if body.published is not None:
        post.published = body.published

        if body.published and not was_published:
            post.publishedAt = datetime.utcnow()

    await session.flush()

    return {
        "data": {
            "id": post.id
        }
    }


@post_router.delete("/delete/{post_id}")
async def delete_post_by_id(
    post_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    result = await session.execute(
        delete(Post)
        .where(
            Post.id == post_id,
            Post.userId == current_user.id,
        )
        .returning(Post.id)
    )

    deleted_post_id = result.scalar_one_or_none()

    if not deleted_post_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or you are not authorized",
        )

    return {
        "message": "Post deleted successfully"
    }

