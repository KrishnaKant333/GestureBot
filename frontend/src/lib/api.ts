const API_URL = process.env.NEXT_PUBLIC_API_URL;

export async function checkBackendHealth(){
    if(!API_URL){
        throw new Error("Backend API URL is not configured.")
    }
    const response = await fetch(`${API_URL}/health`);

    if(!response.ok){
        // ok mtlb 200 generally
        throw new Error("Backend health check failed");
    }
    return response.json();
}