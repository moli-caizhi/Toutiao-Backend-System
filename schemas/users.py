from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# 用户注册请求参数
class UserRequest(BaseModel):
    username: str
    password: str



# user_info 对应的类：基础类(可选) + Info 类（id、用户名）
# 说明：把「同一个用户可能有的、都可能为空的字段」抽出来做成基类，后面继承它就能复用，不用每个类都重复写一遍
class UserInfoBase(BaseModel):
    """
    用户信息基础数据模型
    """
    nickname: Optional[str] = Field(None, max_length=50, description="昵称")
    avatar: Optional[str] = Field(None, max_length=255, description="头像URL")
    gender: Optional[str] = Field(None, max_length=10, description="性别")
    bio: Optional[str] = Field(None, max_length=500, description="个人简介")


# 响应类：继承基础类，再补上「一定有值」的两个字段
class UserInfoResponse(UserInfoBase):
    id: int
    username: str

    # 模型类配置
    model_config = ConfigDict(
        from_attributes=True  # 允许从 ORM 对象属性中取值
    )



# data 数据类型
class UserAuthResponse(BaseModel):
    token: str
    #
    user_info: UserInfoResponse = Field(..., alias="userInfo")

    # 模型类配置
    model_config = ConfigDict(
        populate_by_name=True,  # alias / 字段名兼容 --> 作用：字段名和别名都可以作为输入
        from_attributes=True  # 允许从 ORM 对象属性中取值
    )                         # Pydantic用 “读属性” 的方式取数据，而不是只能用 “读字典键” 的方式
                              # Pydantic 默认只认字典：dict


# 更新用户信息的模型类
class UserUpdateRequest(BaseModel):
    nickname: str = None
    avatar: str = None
    gender: str = None
    bio: str = None
    phone: str = None


# 修改密码的模型类
class UserChangePasswordRequest(BaseModel):
    old_password: str = Field(..., alias="oldPassword", description="旧密码")
    new_password: str = Field(..., min_length=6, alias="newPassword", description="新密码")