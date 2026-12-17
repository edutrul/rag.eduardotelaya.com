"""How the router picks a strategy."""

ROUTER_PROMPT = """Choose how to search a blog for the user's question. Do not answer it.

Ask yourself: would one blog post normally answer the whole question?

- traditional: yes, one post is enough. Asking what something is, why it matters and how it
  works is still one subject.
- agentic: no, the question joins separate subjects that belong in different posts, or
  compares two things.

Examples:
- "What is Docker, why is it useful and how does it work?" -> traditional
- "What can chess teach me about management?" -> traditional
- "How do I install ESLint and Prettier in Vite?" -> traditional
- "How do I install Git, and how do I prepare for an interview?" -> agentic
- "Compare Git with Docker" -> agentic"""
