"""Guest-info RAG tool for Alfred's gala, from the HF Agents Course, Unit 3.

Follows the LangChain tab of the course page "Creating a RAG Tool for Guest
Stories". Differences from the course:
- The retrieval function is named `get_guest_info` (the course reuses the name
  `extract_text` from the previous unit, which is confusing).
- A small `__main__` check runs the retriever without any LLM.

The dataset `agents-course/unit3-invitees` is public course data (fictional
guests), so it is safe to load.
"""

import datasets
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.tools import Tool

# Step 1: load the dataset and turn each guest into a Document
guest_dataset = datasets.load_dataset("agents-course/unit3-invitees", split="train")

docs = [
    Document(
        page_content="\n".join(
            [
                f"Name: {guest['name']}",
                f"Relation: {guest['relation']}",
                f"Description: {guest['description']}",
                f"Email: {guest['email']}",
            ]
        ),
        metadata={"name": guest["name"]},
    )
    for guest in guest_dataset
]

# Step 2: BM25 ranks documents by keyword overlap with the query (no embeddings)
bm25_retriever = BM25Retriever.from_documents(docs)


def get_guest_info(query: str) -> str:
    """Retrieves detailed information about gala guests based on their name or relation."""
    results = bm25_retriever.invoke(query)
    if results:
        # Return the 3 best matches as one text block
        return "\n\n".join([doc.page_content for doc in results[:3]])
    return "No matching guest information found."


# The agent reads `name` and `description` to decide when to call the tool
guest_info_tool = Tool(
    name="guest_info_retriever",
    func=get_guest_info,
    description="Retrieves detailed information about gala guests based on their name or relation.",
)


if __name__ == "__main__":
    # No LLM here: only check that retrieval finds the right guest.
   # print(f"{len(docs)} guests loaded")
    #print(get_guest_info("Lady Ada Lovelace"))
   # print(get_guest_info("quantum physicist"))
    print(get_guest_info("mathematician friend"))
   # print(get_guest_info("Tesla"))
