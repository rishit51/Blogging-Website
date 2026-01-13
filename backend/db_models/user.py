from typing import List, Optional
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Integer,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


# =========================
# User
# =========================
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String, unique=True)
    displayName: Mapped[Optional[str]] = mapped_column(String)
    bio: Mapped[Optional[str]] = mapped_column(String)
    avatar: Mapped[Optional[str]] = mapped_column(String)
    coverImage: Mapped[Optional[str]] = mapped_column(String)
    location: Mapped[Optional[str]] = mapped_column(String)
    website: Mapped[Optional[str]] = mapped_column(String)

    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updatedAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    hashed_password: Mapped[str] = mapped_column(String)

    # Relations
    posts: Mapped[List["Post"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan"
    )
    claps: Mapped[List["Clap"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )
    bookmarks: Mapped[List["Bookmark"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )
    comments: Mapped[List["Comment"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )

    followers: Mapped[List["Follow"]] = relationship(
        foreign_keys="Follow.followingId",
        back_populates="following",
        cascade="all, delete-orphan"
    )
    following: Mapped[List["Follow"]] = relationship(
        foreign_keys="Follow.followerId",
        back_populates="follower",
        cascade="all, delete-orphan"
    )


# =========================
# Post
# =========================
class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(String)
    imageUrl: Mapped[Optional[str]] = mapped_column(String)
    readTime: Mapped[Optional[int]] = mapped_column(Integer)

    published: Mapped[bool] = mapped_column(Boolean, default=False)
    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updatedAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    publishedAt: Mapped[Optional[datetime]] = mapped_column(DateTime)

    userId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True
    )

    author: Mapped["User"] = relationship(back_populates="posts")

    claps: Mapped[List["Clap"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan"
    )
    bookmarks: Mapped[List["Bookmark"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan"
    )
    comments: Mapped[List["Comment"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan"
    )
    tags:Mapped[List['PostTag']]=relationship(
        back_populates="post",
        cascade="all, delete-orphan"
    )

class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True)
    description: Mapped[Optional[str]] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    posts: Mapped[List["PostTag"]] = relationship(
        back_populates="tag",
        cascade="all, delete-orphan"
    )
class PostTag(Base):
    __tablename__ = "post_tags"
    __table_args__ = (
        UniqueConstraint("postId", "tagId"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    postId: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )
    tagId: Mapped[int] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"),
        nullable=False
    )

    post: Mapped["Post"] = relationship(
        back_populates="tags"
    )
    tag: Mapped["Tag"] = relationship(
        back_populates="posts"
    )

# =========================
# Clap
# =========================
class Clap(Base):
    __tablename__ = "claps"
    __table_args__ = (
        UniqueConstraint("userId", "postId"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    userId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    postId: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE")
    )
    count: Mapped[int] = mapped_column(default=1)

    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updatedAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    user: Mapped["User"] = relationship(back_populates="claps")
    post: Mapped["Post"] = relationship(back_populates="claps")


# =========================
# Bookmark
# =========================
class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (
        UniqueConstraint("userId", "postId"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    userId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    postId: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE")
    )
    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    user: Mapped["User"] = relationship(back_populates="bookmarks")
    post: Mapped["Post"] = relationship(back_populates="bookmarks")


# =========================
# Follow (self-relation)
# =========================
class Follow(Base):
    __tablename__ = "follows"
    __table_args__ = (
        UniqueConstraint("followerId", "followingId"),
        CheckConstraint("followerId != followingId", name="no_self_follow"),

    )

    id: Mapped[int] = mapped_column(primary_key=True)
    followerId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    followingId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )

    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    follower: Mapped["User"] = relationship(
        foreign_keys=[followerId],
        back_populates="following"
    )
    following: Mapped["User"] = relationship(
        foreign_keys=[followingId],
        back_populates="followers"
    )


# =========================
# Comment (nested)
# =========================
class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(String)

    userId: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    postId: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE")
    )
    parentId: Mapped[Optional[int]] = mapped_column(
        ForeignKey("comments.id"),nullable=True
    )

    createdAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updatedAt: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    user: Mapped["User"] = relationship(back_populates="comments")
    post: Mapped["Post"] = relationship(back_populates="comments")

    parent: Mapped[Optional["Comment"]] = relationship(
    "Comment",
    remote_side=[id],
    foreign_keys=[parentId],
    back_populates="replies",
)

    replies: Mapped[List["Comment"]] = relationship(
        "Comment",
        foreign_keys=[parentId],
        back_populates="parent",
        cascade="all, delete-orphan",
    )