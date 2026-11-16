import type {MiddlewareHandler} from 'hono'

export const accessLogger: MiddlewareHandler = async(c, next) => {
  const startTime = Date.now()
  try {
    await next()
  }
  finally {
    const endTime = Date.now()
    console.log(
      JSON.stringify({
        timestamp: new Date(startTime).toISOString(),
        method: c.req.method,
        path: c.req.path,
        query: c.req.query(),
        statusCode: c.res.status,
        processMsec: endTime - startTime
      })
    )
  }
}
