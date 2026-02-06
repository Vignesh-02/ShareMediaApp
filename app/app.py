from typing import final

from fastapi import FastAPI, HTTPException, UploadFile, Depends, Form, Request, File
from starlette.middleware.cors import CORSMiddleware

from app.schemas import UserRead, UserCreate, UserUpdate
from app.db import Post, create_db_and_tables, get_async_session, User
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import  select
from app.images import imagekit
from app.users import auth_backend, current_active_user, fastapi_users

import base64
import shutil
import os
import uuid
import tempfile

from fastapi.concurrency import run_in_threadpool

print(type(imagekit))
print(dir(imagekit))


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield


app=FastAPI(lifespan=lifespan)

app.include_router(fastapi_users.get_auth_router(auth_backend), prefix="/auth/jwt", tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead, UserCreate), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users", tags=["users"])


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




# uploading to the db
@app.post("/upload")
async def upload_file(
        file: UploadFile = File(...),
        caption: str = Form(...),
        user: User = Depends(current_active_user),
        session: AsyncSession = Depends(get_async_session),
):
    temp_file_path = None

    try:
        # creating a temp file object (temp mp4, jpeg, png)
        file.file.seek(0)

        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file.file)

        upload_result = imagekit.files.upload(
            file=open(temp_file_path,"rb"),
            file_name=file.filename,
            use_unique_file_name=True,
            folder="/posts",
            tags=["backend-upload-viguito"]
        )

        print(upload_result)

        # if not upload_result or "url" not in upload_result:
        #         raise HTTPException(status_code=500, detail="Image upload failed")


        post = Post(
            user_id=user.id,
            caption=caption,
            url=upload_result.url,
            file_type="video" if file.content_type.startswith("video") else "image",
            file_name=upload_result.name
        )


        session.add(post)
        await session.commit()
        await session.refresh(post)
#   WE HYDRATE THE DATA SO THAT WE GET THE FIELDS ID AND CREATED_AT AS WELL
        return post

            #     {
           #     "id": post.id,
            #     "caption": post.caption,
            #     "url": post.url,
            #     "file_type": post.file_type,
            #     "file_name": post.file_name,
            #     "created_at": post.created_at.isoformat(),
            # }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        file.file.close()



# retrieving data from the db
@app.get("/feed")
async def get_feed(
        session: AsyncSession = Depends(get_async_session),
        user: User = Depends(current_active_user),
):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    # result is a cursor object
    # converting the post into a list

    posts = [row[0] for row in result.all()]

    result = await session.execute(select(User))
    users = [row[0] for row in result.all()]
    user_dict = { u.id: u.email for u in users }

    posts_data=[]
    for post in posts:
        posts_data.append({
            "id": str(post.id),
            "user_id": str(post.user_id),
            "caption": post.caption,
            "url": post.url,
            "file_type": post.file_type,
            "file_name": post.file_name,
            "created_at": post.created_at.isoformat(),
            "is_owner": post.user_id == user.id,
            "email": user_dict.get(post.user_id, "Unknown"),
        })

    return  {"posts": posts_data}


@app.get("/posts/{post_id}")
async def get_post(post_id: str, session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user),):
    try:
#         converting id to uuid for comparison check
# not converting into uuid as we are storing post id as string
#         post_uuid = uuid.UUID(post_id)

        result = await session.execute(select(Post).where(Post.id == post_id))
        # returns the first post which matches
        print(result)
        post = result.scalars().first()

        print(post)


        result = await session.execute(select(User))
        users = [row[0] for row in result.all()]
        user_dict = {u.id: u.email for u in users}


        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        if post.user_id != user.id:
            raise HTTPException(status_code=403, detail="You don't have permission to delete this post")


        return {
            "success": True,
            "message": "Post retrieved successfully",
            "post": {
                "id": post.id,
                "caption": post.caption,
                "url": post.url,
                "file_type": post.file_type,
                "file_name": post.file_name,
                "created_at": post.created_at.isoformat(),
                "email": user_dict.get(post.user_id, "Unknown"),
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/posts/{post_id}")
async def delete_post(post_id: str, session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user),):
    try:
         # converting id to uuid for comparison check
        # not converting into uuid as we are storing post id as string
        # post_uuid = uuid.UUID(post_id)

        result = await session.execute(select(Post).where(Post.id == post_id))
        # returns the first post which matches
        post = result.scalars().first()

        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        if post.user_id != user.id:
            raise HTTPException(status_code=403, detail="You don't have permission to delete this post")

        await session.delete(post)
        await session.commit()

        return {"success": True, "message": "Post deleted successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def hello():
    return {"message": "Hello World"}