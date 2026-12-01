import { Hono } from 'hono'
import indexHtml from './index.html'

const app = new Hono()

// Serve the static frontend on the root path.
app.get('/', (c) => {
  return c.html(indexHtml)
})

app.get('/api/hello', (c) => {
  return c.json({
    message: 'Hello from Hono!',
    success: true,
    timestamp: new Date().toISOString()
  })
})

export default app
