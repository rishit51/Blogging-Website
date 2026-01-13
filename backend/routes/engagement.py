from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from db_connection import get_db_session
from dependency import get_current_user
from db_models.user import User
from db_models.user import *
from routes.blogs import calculate_read_time


engagement_router = APIRouter(prefix="/api/v1/stats")


@engagement_router.post("/clap/{post_id}")
async def toggle_clap(
    post_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Check post exists
    post_exists = await session.scalar(
        select(Post.id).where(Post.id == post_id)
    )

    if not post_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # Check existing clap
    existing_clap = await session.scalar(
        select(Clap).where(
            Clap.userId == current_user.id,
            Clap.postId == post_id,
        )
    )

    if existing_clap:
        # Unclap
        await session.delete(existing_clap)
        is_clapped = False
    else:
        # Clap
        clap = Clap(
            userId=current_user.id,
            postId=post_id,
            count=1,
        )
        session.add(clap)
        is_clapped = True

    await session.flush()

    # Get updated clap count
    clap_count = await session.scalar(
        select(func.coalesce(func.sum(Clap.count), 0))
        .where(Clap.postId == post_id)
    )

    await session.commit()

    return {
        "data": {
            "isClapped": is_clapped,
            "clapCount": clap_count,
        }
    }



@engagement_router.post("/bookmark/{post_id}")
async def toggle_bookmark(
    post_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Check post exists
    post_exists = await session.scalar(
        select(Post.id).where(Post.id == post_id)
    )

    if not post_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # Check existing bookmark
    existing_bookmark = await session.scalar(
        select(Bookmark).where(
            Bookmark.userId == current_user.id,
            Bookmark.postId == post_id,
        )
    )

    if existing_bookmark:
        # Unbookmark
        await session.delete(existing_bookmark)
        is_bookmarked = False
    else:
        # Bookmark
        bookmark = Bookmark(
            userId=current_user.id,
            postId=post_id,
        )
        session.add(bookmark)
        is_bookmarked = True

    await session.commit()

    return {
        "data": {
            "isBookmarked": is_bookmarked
        }
    }
    
    

@engagement_router.get("/bookmarks")
async def get_user_bookmarks(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * limit

    bookmarks = (
        await session.execute(
            select(Bookmark).options(selectinload(Bookmark.post)
            .selectinload(Post.author),

            selectinload(Bookmark.post)
            .selectinload(Post.claps),

            selectinload(Bookmark.post)
            .selectinload(Post.comments),

            selectinload(Bookmark.post)
            .selectinload(Post.tags)
            .selectinload(PostTag.tag),)
            .where(Bookmark.userId == current_user.id)
            .order_by(Bookmark.createdAt.desc())
            .offset(offset)
            .limit(limit)
        )
    ).scalars().all()

    formatted_bookmarks = []

    for bookmark in bookmarks:
        post = bookmark.post

        read_time = (
            post.readTime
            or calculate_read_time(post.description or "")
        )

        formatted_bookmarks.append(
            {
                "id": str(post.id),
                "title": post.title,
                "description": post.description,
                "createdAt": post.createdAt.isoformat(),
                "readTime": read_time,
                "imageUrl": post.imageUrl,
                "User": {
                    "username": post.author.username,
                    "displayName": post.author.displayName,
                    "avatar": post.author.avatar,
                },
                "clapCount": len(post.claps),
                "responseCount": len(post.comments),
                "tags": [pt.tag.name for pt in post.tags],
                "bookmarkedAt": bookmark.createdAt.isoformat(),
            }
        )

    return {
        "data": formatted_bookmarks,
        "pagination": {
            "page": page,
            "limit": limit,
            "hasMore": len(bookmarks) == limit,
        },
    }
    
    



class AddCommentBody(BaseModel):
    content: str
    parentId: Optional[int] = None
    
@engagement_router.post(
    "/comment/{post_id}",
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    post_id: int,
    body: AddCommentBody,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    content = body.content.strip()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Comment content is required",
        )

    # Check post exists
    post_exists = await session.scalar(
        select(Post.id).where(Post.id == post_id)
    )
    if not post_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # Validate parent comment (if provided)
    if body.parentId:
        parent = await session.scalar(
            select(Comment).where(Comment.id == body.parentId).options(selectinload(Comment.replies))
        )

        if not parent or parent.postId != post_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid parent comment",
            )

    # Create comment
    comment = Comment(
        content=content,
        userId=current_user.id,
        postId=post_id,
        parentId=body.parentId,
    )

    session.add(comment)
    await session.flush()
    await session.refresh(comment)

    formatted_comment = {
        "id": comment.id,
        "content": comment.content,
        "createdAt": comment.createdAt.isoformat(),
        "updatedAt": comment.updatedAt.isoformat(),
        "parentId": comment.parentId,
        "user": {
            "username": current_user.username,
            "displayName": current_user.displayName,
            "avatar": current_user.avatar,
        },
        "repliesCount": 0,
    }

    await session.commit()

    return {
        "data": formatted_comment
    }
    
@engagement_router.get(
    "/comments/{post_id}",
    status_code=status.HTTP_201_CREATED,
)
async def get_post_comments(
    post_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_db_session),
):
    offset = (page - 1) * limit

    # Fetch top-level comments
    comments = (
        await session.execute(
            select(Comment)
            .where(
                Comment.postId == post_id,
                Comment.parentId.is_(None),
            )
            .options(selectinload(Comment.replies).selectinload(Comment.user),selectinload(Comment.user))
            .order_by(Comment.createdAt.desc())
            .offset(offset)
            .limit(limit)
        )
    ).scalars().all()

    formatted_comments = []

    for comment in comments:
        # Limit replies to first 3, ordered oldest first
        replies = sorted(
            comment.replies,
            key=lambda r: r.createdAt
        )[:3]

        formatted_comments.append(
            {
                "id": comment.id,
                "content": comment.content,
                "createdAt": comment.createdAt.isoformat(),
                "updatedAt": comment.updatedAt.isoformat(),
                "user": {
                    "username": comment.user.username,
                    "displayName": comment.user.displayName,
                    "avatar": comment.user.avatar,
                },
                "repliesCount": len(comment.replies),
                "replies": [
                    {
                        "id": reply.id,
                        "content": reply.content,
                        "createdAt": reply.createdAt.isoformat(),
                        "updatedAt": reply.updatedAt.isoformat(),
                        "user": {
                            "username": reply.user.username,
                            "displayName": reply.user.displayName,
                            "avatar": reply.user.avatar,
                        },
                        "repliesCount": 0,
                    }
                    for reply in replies
                ],
            }
        )

    return {
        "data": formatted_comments,
        "pagination": {
            "page": page,
            "limit": limit,
            "hasMore": len(comments) == limit,
        },
    }


class UpdateCommentBody(BaseModel):
    content: str
@engagement_router.put('/comment/{comment_id}')
async def update_comment(
    comment_id: int,
    body: UpdateCommentBody,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    content = body.content.strip()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Comment content is required",
        )

    # Fetch comment
    comment = await session.scalar(
        select(Comment).where(Comment.id == comment_id).options(selectinload(Comment.user),selectinload(Comment.replies))
    )

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    # Ownership check
    if comment.userId != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized to edit this comment",
        )

    # Update
    comment.content = content
    await session.commit()
    await session.refresh(comment)

    formatted_comment = {
        "id": comment.id,
        "content": comment.content,
        "createdAt": comment.createdAt.isoformat(),
        "updatedAt": comment.updatedAt.isoformat(),
        "parentId": comment.parentId,
        "user": {
            "username": comment.user.username,
            "displayName": comment.user.displayName,
            "avatar": comment.user.avatar,
        },
        "repliesCount": len(comment.replies),
    }

    return {
        "data": formatted_comment
    }
    
@engagement_router.delete('/comment/{comment_id}')  
async def delete_comment(
    comment_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Fetch comment
    comment = await session.scalar(
        select(Comment).where(Comment.id == comment_id)
    )

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    # Ownership check
    if comment.userId != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized to delete this comment",
        )

    # Delete comment (replies cascade automatically)
    await session.delete(comment)
    await session.commit()

    return {
        "message": "Comment deleted successfully"
    }