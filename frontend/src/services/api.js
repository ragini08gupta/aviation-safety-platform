const API_BASE_URL = "http://localhost:5000/api";
export const searchAccidents = (params = {}) =>
  api.get("/search", { params });

export const getFilterOptions = () =>
  api.get("/filters/options");
export async function getSummary() {
  // To be implemented when backend is ready
}

export async function getAccidents() {
  // To be implemented when backend is ready
}

export async function getAccident(id) {
  // To be implemented when backend is ready
}
export async function predictAccident(data) {

  // Temporary

  return Promise.resolve({

      data:{

          severity:"Major",

          confidence:92

      }

  });

}