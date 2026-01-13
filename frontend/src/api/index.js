const BASE_URL =
  import.meta.env.VITE_BASE_URL || process.env.REACT_APP_BASE_URL;

const getAuthHeaders = async () => {
    const accessToken = localStorage.getItem("access_token");
  if (!accessToken) {
    console.warn("No access token found for API request.");
  }

  return {
    "Authorization": `Bearer ${accessToken || ""}`,
    "Content-Type": "application/json",
  };
};

const handleApiError = async (response) => {
  if (response.status === 401 || response.status === 403) {
    window.location.href = "/signin";
    return new Promise(() => {});
  }
  const errorResult = await response.json().catch(() => ({
    error: `An unknown error occurred (status: ${response.status})`,
  }));
  throw new Error(errorResult.error || "An unexpected error occurred.");
};

export const api = {
  async getFeed() {
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/blog/feed`, { headers });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getPostById(postId){
    const response = await fetch(`${BASE_URL}/api/v1/blog/${postId}`);
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getAllPost() {
    const response = await fetch(`${BASE_URL}/api/v1/blog/allPosts`);
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async editPostById(
    postId,
    title,
    description,
    imageTempKey = null
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/blog/edit/${postId}`, {
      method: "PUT",
      headers,
      body: JSON.stringify({ title, description, imageTempKey }),
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async createPost(
    title,
    description,
    imageTempKey = null
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/blog/create`, {
      method: "POST",
      headers,
      body: JSON.stringify({ title, description, imageTempKey, published: true }),
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getUserProfile(username) {
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/user/${username}`, {
      headers,
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getUserPosts(
    username,
    page = 1
  ) {
    const headers = await getAuthHeaders();
    const response = await fetch(
      `${BASE_URL}/api/v1/user/${username}/posts?page=${page}&limit=10`,
      {
        headers,
      }
    );
    if (!response.ok) await handleApiError(response);
    return await response.json();
  },

  async updateUserProfile(
    payload
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/user/profile`, {
      method: "PUT",
      headers,
      body: JSON.stringify(payload),
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getUserBookmarks(
    page=1
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(
      `${BASE_URL}/api/v1/stats/bookmarks?page=${page}&limit=10`,
      { headers }
    );
    if (!response.ok) await handleApiError(response);
    return await response.json();
  },

  async toggleClap(
    postId
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/stats/clap/${postId}`, {
      method: "POST",
      headers,
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async toggleBookmark(postId) {
    const headers = await getAuthHeaders();
    const response = await fetch(
      `${BASE_URL}/api/v1/stats/bookmark/${postId}`,
      { method: "POST", headers }
    );
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async toggleFollow(username){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/user/follow/${username}`, {
      method: "POST",
      headers,
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async getPostComments(
    postId,
    page,
    limit
  ) {
    const response = await fetch(
      `${BASE_URL}/api/v1/stats/comments/${postId}?page=${page}&limit=${limit}`
    );
    if (!response.ok) await handleApiError(response);
    return await response.json();
  },

  async addComment(
    postId,
    payload
  ){
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}/api/v1/stats/comment/${postId}`, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    });
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async updateComment(
    commentId,
    payload
  ) {
    const headers = await getAuthHeaders();
    const response = await fetch(
      `${BASE_URL}/api/v1/stats/comment/${commentId}`,
      { method: "PUT", headers, body: JSON.stringify(payload) }
    );
    if (!response.ok) await handleApiError(response);
    return (await response.json()).data;
  },

  async deleteComment(commentId) {
    const headers = await getAuthHeaders();
    const response = await fetch(
      `${BASE_URL}/api/v1/stats/comment/${commentId}`,
      { method: "DELETE", headers }
    );
    if (!response.ok) await handleApiError(response);
  },

   async presignUpload(payload) {
    const res = await fetch(`${BASE_URL}/buckets/presign`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  
    if (!res.ok) {
      throw new Error("Failed to get presigned upload URL");
    }
  
    return res.json();
  }
};
