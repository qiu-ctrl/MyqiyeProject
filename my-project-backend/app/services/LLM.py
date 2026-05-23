
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_openai import ChatOpenAI

import os
from dotenv import load_dotenv
from functools import lru_cache

load_dotenv(override=True)

QWEN_API_KEY = os.getenv('QWEN_API_KEY')
ChatGPT_API_KEY = os.getenv('ChatGPT_API_KEY')
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')
QWEN_EMBEDDING_API_KEY = os.getenv('QWEN_EMBEDDING_API_KEY')
DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY')

QWEN_BASE_URL = os.getenv('QWEN_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')


@lru_cache()
def get_llm_qwen():
    """延迟初始化 LLM，只有在首次调用时才创建"""
    if not QWEN_API_KEY:
        raise ValueError("QWEN_API_KEY is not set. Please configure your API key in the .env file.")
    return ChatOpenAI(
        model="qwen2.5-72b-instruct",
        temperature=0.7,
        api_key=QWEN_API_KEY,
        base_url=QWEN_BASE_URL,
        request_timeout=60,
        max_retries=2,
    )


@lru_cache()
def get_embedding_model():
    """延迟初始化 Embedding 模型"""
    if not QWEN_EMBEDDING_API_KEY:
        raise ValueError("QWEN_EMBEDDING_API_KEY is not set.")
    return DashScopeEmbeddings(
        model="text-embedding-v3",
        dashscope_api_key=QWEN_EMBEDDING_API_KEY
    )


# 兼容旧代码的别名（使用延迟加载）
class LazyProxy:
    """延迟代理类，用于在访问时触发初始化"""
    def __init__(self, factory):
        self._factory = factory
        self._instance = None
    
    def _get_instance(self):
        if self._instance is None:
            self._instance = self._factory()
        return self._instance
    
    def __getattr__(self, name):
        return getattr(self._get_instance(), name)

LLM_QWEN = LazyProxy(get_llm_qwen)
embedding_model = LazyProxy(get_embedding_model)
QWEN_embedding_model = embedding_model


# ====== Rerank重排序大模型 ======
import requests
from typing import List, Dict, Any

RERANK_URL = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
RERANK_MODEL = "qwen3-vl-rerank"


def call_rerank_api(query: str, documents: List[str], top_n: int = 3) -> List[Dict[str, Any]]:
    """调用 DashScope API 进行文本重排序"""
    if not DASHSCOPE_API_KEY:
        print("[Rerank] DASHSCOPE_API_KEY not configured, returning original order")
        return [{"text": doc, "relevance_score": 0} for doc in documents]

    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": RERANK_MODEL,
        "input": {
            "query": query,
            "documents": documents
        },
        "parameters": {
            "return_documents": True,
            "top_n": top_n
        }
    }

    try:
        response = requests.post(RERANK_URL, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()

        reranked_results = []
        for item in result['output']['results']:
            reranked_results.append({
                "index": item['index'],
                "relevance_score": item['relevance_score'],
                "text": item['document']['text']
            })
        return reranked_results

    except requests.exceptions.RequestException as e:
        print(f"[Rerank] API call failed: {e}")
        return [{"text": doc, "relevance_score": 0} for doc in documents]
