import axiosInstance from "../axiosInstance";
import { DepartmentalSales, DepartmentalSalesResponse } from "../model/departmentalSales";
import { DepartmentalSalesEndpoints } from "./endpoints";


const uploadDepartmentalSales = async (data: FormData): Promise<any> => {
  try {
    console.log("Uploading departmental sales with data:", data);
    const response = await axiosInstance.post(DepartmentalSalesEndpoints.upload_file, data);
    return response.data;
  } catch (error) {
    console.error("Error uploading departmental sales:", error);
    throw error;
  }
};

const getDepartmentalSalesJobs = async (id:string): Promise<any> => {
  try {
    const response = await axiosInstance.get(`${DepartmentalSalesEndpoints.jobs}${id}/`);
    return response.data;
  } catch (error) {
    console.error("Error fetching departmental sales jobs:", error);
    throw error;
  }
};

const getDepartmentalSalesById = async (id: number): Promise<DepartmentalSalesResponse> => {
  try {
    const response = await axiosInstance.get(`${id}/${DepartmentalSalesEndpoints.get_file}`);
    return response.data;
  } catch (error) {
    console.error("Error fetching departmental sales:", error);
    throw error;
  }
};


export const DepartmentalSalesService = {
  uploadDepartmentalSales,
  getDepartmentalSalesById,
  getDepartmentalSalesJobs,
};