from fastapi import FastAPI,HTTPException,File,UploadFile,Depends,Form
from .schemas import CreatePost,PostResponse,UserRead,UserCreate,UserUpdate 
from .db import Post,craete_db_and_tables,get_async_session,User
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from .images import imagekit
from .users import current_active_user,fastapi_users,auth_backend
import shutil
import os
import tempfile
import uuid



#when app is run its gonna create the database and tables if they dont exist already
@asynccontextmanager
async def lifespan(app:FastAPI):
    await craete_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(fastapi_users.get_auth_router(auth_backend), prefix="/auth/jwt", tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead,UserCreate), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"] )
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users ", tags=["users"])

@app.get("/")
def read_root():
    return {"Hello": "World"}


# all_posts = {1:{"title": "First Post", "content": "This is the first post"},
#              2:{"title": "Second Post", "content": "This is the second post"},
#              3:{"title": "Third Post", "content": "This is the third post"}}

# @app.get("/all_posts")
# def read_all_posts(limit: int = None):
#     if limit:
#         return list(all_posts.values())[:limit]
#     return all_posts

# @app.get("/posts/{id}")
# def get_post(id: int)->PostResponse:
#     if id not in all_posts:
#         raise HTTPException(status_code=404, detail="Post not found")
#     return all_posts[id]

# @app.post("/posts")
# def create_post(post: CreatePost)-> PostResponse:
#     new_post={"title": post.title, "content": post.content}
#     all_posts[len(all_posts)+1] = new_post
#     return new_post

@app.post("/upload")
async def upload_file(file: UploadFile = File(...),user:User=Depends(current_active_user),caption: str = Form(""), session: AsyncSession = Depends(get_async_session)):
    temp_file_path=None
    try:
        with tempfile.NamedTemporaryFile(delete=False,suffix=os.path.splitext(file.filename)[1]) as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        upload_result = imagekit.files.upload(
            file=open(temp_file_path, "rb"),
            file_name=file.filename,
            tags=["fastapi_upload"]
            )
        
        if upload_result:
            
            post=Post(
                user_id = user.id,  
                caption=caption,
                url=upload_result.url,
                file_type="video" if file.content_type.startswith("video") else "image",
                file_name=file.filename
                )
            session.add(post)
            await session.commit()  
            await session.refresh(post)
            return post
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # if temp_file_path and os.path.exists(temp_file_path):
        #     os.remove(temp_file_path)
        file.file.close()    
    

@app.get("/feed", response_model=list[PostResponse])
async def get_feed(session: AsyncSession = Depends(get_async_session),user:User=Depends(current_active_user)):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    # posts = result.fetchall()
    posts = result.scalars().all()
    # posts = [row[0] for row in result.all()]
    
    posts_data = []
    for post in posts:
        posts_data .append({
            "id": str(post.id),
            "user_id": str(post.user_id),
            "caption": post.caption,
            "url": post.url,
            "file_type": post.file_type,
            "file_name": post.file_name,
            "created_at": post.created_at.isoformat(),
            "is_owner": post.user_id == user.id
        })
        posts_data.append(posts_data)
    return posts_data

@app.delete("/posts/{post_id}")
async def delete_post(post_id: str, session: AsyncSession = Depends(get_async_session),user:User=Depends(current_active_user)):
    try:
        post_uuid = uuid.UUID(post_id)

        result = await session.execute(select(Post).where(Post.id == post_uuid))
        post = result.scalar_one_or_none()
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        if post.user_id != user.id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this post")
        
        await session.delete(post)
        await session.commit()
        return {"detail": "Post deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))