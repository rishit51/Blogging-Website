from typing import Optional
from fastapi import APIRouter,Depends, HTTPException, Query,status
from sqlalchemy import func, select
from dependency import get_current_user, optional_current_user
from db_models.user import *
from sqlalchemy.ext.asyncio import AsyncSession
from db_connection import get_db_session
from models.user import UpdateUserProfileBody
import boto3
from constants import PUBLIC_S3_BASE,PRIVATE_S3_BASE

s3 = boto3.client(
    "s3",
    endpoint_url=PUBLIC_S3_BASE,
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin",
    region_name="us-east-1"
)

BUCKET = 'blog-media'
user_router = APIRouter(prefix="/api/v1/user")



@user_router.get("/{username}")
async def get_profile(
    username: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(optional_current_user),
):
    # Fetch user by username
    result = await session.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Counts
    posts_count = await session.scalar(
        select(func.count(Post.id)).where(
            Post.userId == user.id,
            Post.published.is_(True),
        )
    )

    followers_count = await session.scalar(
        select(func.count(Follow.id)).where(
            Follow.followingId == user.id
        )
    )

    following_count = await session.scalar(
        select(func.count(Follow.id)).where(
            Follow.followerId == user.id
        )
    )

    # Viewer-specific flags
    is_following = False
    is_own_profile = False

    if current_user:
        is_own_profile = current_user.id == user.id

        is_following = await session.scalar(
            select(func.count(Follow.id)).where(
                Follow.followerId == current_user.id,
                Follow.followingId == user.id,
            )
        ) > 0

    user_profile = {
        "id": user.id,
        "username": user.username,
        "displayName": user.displayName or user.username,
        "bio": user.bio or "",
        "avatar": user.avatar
        or f"https://api.dicebear.com/7.x/initials/svg?seed={user.username}",
        "coverImage": user.coverImage,
        "location": user.location,
        "website": user.website,
        "joinedDate": user.createdAt.isoformat(),
        "followersCount": followers_count,
        "followingCount": following_count,
        "postsCount": posts_count,
        "isFollowing": is_following,
        "isOwnProfile": is_own_profile,
    }

    return {"data": user_profile}


    

@user_router.get("/{username}/posts")
async def get_user_posts(
    username: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(optional_current_user),
):
    offset = (page - 1) * limit

    # Fetch user
    result = await session.execute(
        select(User.id).where(User.username == username)
    )
    user_id = result.scalar_one_or_none()

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Fetch posts
    posts_result = await session.execute(
        select(Post)
        .where(
            Post.userId == user_id,
            Post.published.is_(True),
        )
        .order_by(Post.publishedAt.desc())
        .offset(offset)
        .limit(limit)
    )

    posts: List[Post] = posts_result.scalars().all()

    formatted_posts = []

    for post in posts:
        # Counts
        clap_count = await session.scalar(
            select(func.count(Clap.id)).where(Clap.postId == post.id)
        )

        comment_count = await session.scalar(
            select(func.count(Comment.id)).where(Comment.postId == post.id)
        )

        bookmark_count = await session.scalar(
            select(func.count(Bookmark.id)).where(Bookmark.postId == post.id)
        )

        # Viewer-specific flags
        is_clapped = False
        is_bookmarked = False

        if current_user:
            is_clapped = await session.scalar(
                select(func.count(Clap.id)).where(
                    Clap.postId == post.id,
                    Clap.userId == current_user.id,
                )
            ) > 0

            is_bookmarked = await session.scalar(
                select(func.count(Bookmark.id)).where(
                    Bookmark.postId == post.id,
                    Bookmark.userId == current_user.id,
                )
            ) > 0

        # Tags
        tags_result = await session.execute(
            select(Tag.name)
            .join(PostTag, PostTag.tagId == Tag.id)
            .where(PostTag.postId == post.id)
        )
        tags = tags_result.scalars().all()

        # Read time (same logic as frontend)
        description_text = post.description or ""
        word_count = len(description_text.split())
        read_time = post.readTime or max(1, (word_count + 224) // 225)

        formatted_posts.append(
            {
                "id": str(post.id),
                "title": post.title,
                "description": post.description,
                "createdAt": post.createdAt.isoformat(),
                "publishedAt": post.publishedAt.isoformat()
                if post.publishedAt
                else None,
                "readTime": read_time,
                "imageUrl": post.imageUrl,
                "User": {
                    "username": post.author.username,
                    "displayName": post.author.displayName,
                    "avatar": post.author.avatar,
                },
                "clapCount": clap_count,
                "responseCount": comment_count,
                "bookmarkCount": bookmark_count,
                "isClapped": is_clapped,
                "isBookmarked": is_bookmarked,
                "tags": tags,
            }
        )

    return {
        "data": formatted_posts,
        "pagination": {
            "page": page,
            "limit": limit,
            "hasMore": len(posts) == limit,
        },
    }
    
    

@user_router.put("/profile")
async def update_user_profile(
    body: UpdateUserProfileBody,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Username uniqueness check (if updating)
    if body.username:
        result = await session.execute(
            select(User.id).where(
                User.username == body.username,
                User.id != current_user.id,
            )
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already taken",
            )
    
    # Apply updates only if provided
    update_data = {
        k: v
        for k, v in body.model_dump().items()
        if v is not None
    }
    if update_data.get("avatar") and update_data["avatar"].startswith("blog-images/temp/"):
        update_data["avatar"] = promote_temp_image_to_user(
            temp_key=update_data["avatar"],
            user_id=current_user.id,
            kind="avatars",
        )

    # Promote coverImage temp key -> final object url
    if update_data.get("coverImage") and update_data["coverImage"].startswith("blog-images/temp/"):
        update_data["coverImage"] = promote_temp_image_to_user(
            temp_key=update_data["coverImage"],
            user_id=current_user.id,
            kind="covers",
        )
    for field, value in update_data.items():
        setattr(current_user, field, value)

    await session.commit()
    await session.refresh(current_user)

    # Counts
    posts_count = await session.scalar(
        select(func.count(Post.id)).where(
            Post.userId == current_user.id,
            Post.published.is_(True),
        )
    )

    followers_count = await session.scalar(
        select(func.count(Follow.id)).where(
            Follow.followingId == current_user.id
        )
    )

    following_count = await session.scalar(
        select(func.count(Follow.id)).where(
            Follow.followerId == current_user.id
        )
    )

    user_profile = {
        "id": current_user.id,
        "username": current_user.username,
        "displayName": current_user.displayName or current_user.username,
        "bio": current_user.bio or "",
        "avatar": current_user.avatar
        or f"https://api.dicebear.com/9.x/thumbs/svg?seed={current_user.username}",
        "coverImage": current_user.coverImage,
        "location": current_user.location,
        "website": current_user.website,
        "email": current_user.email,
        "joinedDate": current_user.createdAt.isoformat(),
        "followersCount": followers_count,
        "followingCount": following_count,
        "postsCount": posts_count,
        "isOwnProfile": True,
    }

    return {"data": user_profile}

def promote_temp_image_to_user(

    temp_key: str,
    user_id: int,
    kind: str,  
) -> str:
    if not temp_key.startswith("blog-images/temp/"):
        raise HTTPException(
            status_code=400,
            detail="Invalid image key",
        )

    # blog-images/temp/<file> -> blog-images/<kind>/<userId>/<file>
    file_name = temp_key.split("/")[-1]
    final_key = f"blog-images/{kind}/{user_id}/{file_name}"

    try:
        s3.copy_object(
            Bucket=BUCKET,
            CopySource={"Bucket": BUCKET, "Key": temp_key},
            Key=final_key,
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to process uploaded image",
        )

    # best effort cleanup
    try:
        s3.delete_object(Bucket=BUCKET, Key=temp_key)
    except Exception:
        pass

    return f"{PRIVATE_S3_BASE}/{BUCKET}/{final_key}"

@user_router.post("/follow/{username}")
async def toggle_follow(
    username: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    follower_id = current_user.id

    # Find user to follow
    result = await session.execute(
        select(User).where(User.username == username)
    )
    user_to_follow = result.scalar_one_or_none()

    if not user_to_follow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if user_to_follow.id == follower_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot follow yourself",
        )

    # Check existing follow
    result = await session.execute(
        select(Follow).where(
            Follow.followerId == follower_id,
            Follow.followingId == user_to_follow.id,
        )
    )
    existing_follow = result.scalar_one_or_none()

    if existing_follow:
        # Unfollow
        await session.delete(existing_follow)
        is_following = False
    else:
        # Follow
        follow = Follow(
            followerId=follower_id,
            followingId=user_to_follow.id,
        )
        session.add(follow)
        is_following = True

    await session.commit()

    return {
        "data": {
            "isFollowing": is_following
        }
    }