from src.extensions.orm import ORMapper
from src.extensions.jwt import JWTAuth
from src.extensions.res import ResSetup

orm = ORMapper()
jwt = JWTAuth()
res = ResSetup()

extensions: tuple[ORMapper, JWTAuth, ResSetup] = (orm, jwt, res)
