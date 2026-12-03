from __future__ import annotations

import json
import os
import time
from urllib.parse import quote

import requests

from accelerator_dataverse_hew.dataverse_utils.dataverse_config import DataverseConfig
from accelerator_dataverse_hew.crosswalks.publication.v1 import (
    CrosswalkContext,
    DataversePublicationProjection,
    crosswalk_jsonld_publication,
)
import logging

logger = logging.getLogger()


class DataverseListing:
    """
    Data structure holding result of a 'list datasets in a dataverse collection'
    """

    def __init__(self):
        self.id = 0
        self.identifier = ""
        self.persistent_url = ""
        self.protocol = ""
        self.authority = ""
        self.separator = "/"
        self.publisher = ""
        self.storage_identifier = ""
        self.dataset_type = ""
        self.type = ""


    @staticmethod
    def from_dict(json_data:dict):
        """
        From a dict representation from the API, return a DataverseListing object.
        :param json_data: dict with entry
        :return: DataverseListing for that entry
        """

        listing = DataverseListing()
        listing.id = json_data["id"]
        listing.identifier = json_data["identifier"]
        listing.persistent_url = json_data["persistentUrl"]
        listing.protocol = json_data["protocol"]
        listing.authority = json_data["authority"]
        listing.separator = json_data["separator"]
        listing.publisher = json_data["publisher"]
        listing.storage_identifier = json_data["storageIdentifier"]
        listing.dataset_type = json_data["datasetType"]
        listing.type = json_data["type"]
        return listing

    def format_pid(self) -> str:
        """Format a persistent identifier for API calls"""
        return "{0}:{1}/{2}".format(self.protocol, self.authority, self.identifier)

class DataverseDisseminationResult:
    """
    Information about storing a dataset in a dataverse collection, including the pid of the dataset
    and any error or reponse information.
    """

    def __init__(
        self,
        pid: str = "",
        success: bool = True,
        message: str = "",
        status_code: int = 0,
        api_url: str = "",
    ):
        self.pid = pid
        self.success = success
        self.message = message
        self.status_code = status_code
        self.api_url = api_url

    @staticmethod
    def from_dict(json_dict:dict):
        result = DataverseDisseminationResult()
        result.pid = json_dict["pid"]
        result.success = json_dict["success"]
        result.message = json_dict["message"]
        result.api_url = json_dict["api_url"]
        result.status_code = json_dict["status_code"]
        return result

    def to_dict(self):
        return {
            "pid": self.pid,
            "success": self.success,
            "message": self.message,
            "api_url": self.api_url,
            "status_code": self.status_code
        }

class DataverseConnector:
    """Small Dataverse API client for HEW publication projections."""

    def __init__(self, dataverse_config: DataverseConfig, session: requests.Session | None = None):
        self.dataverse_config = dataverse_config
        self.session = session or requests.Session()


    @property
    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.dataverse_config.api_key:
            headers["X-Dataverse-key"] = self.dataverse_config.api_key
        return headers

    def _response_result(self, response: requests.Response) -> dict:
        try:
            response.raise_for_status()
        except requests.HTTPError as error:
            detail = response.text.strip()
            if detail:
                raise requests.HTTPError(
                    f"{error}; response body: {detail}", response=response
                ) from error
            raise
        result = response.json()
        if result.get("status") not in (None, "OK"):
            raise RuntimeError(f"Dataverse request failed: {result}")
        return result

    def create_dataset_from_dict(
        self, dataverse: str, dataverse_dataset: dict, publish: bool = False
    ) -> DataverseDisseminationResult:
        """Create a dataset and optionally publish it as a major release."""
        target = quote(dataverse, safe="")
        response = self.session.post(
            f"{self.dataverse_config.dataverse_host.rstrip('/')}/api/dataverses/{target}/datasets",
            headers=self._headers,
            json=dataverse_dataset,
        )
        result = self._response_result(response)
        data = result.get("data") or {}
        dissemination_result = DataverseDisseminationResult(
            pid=data.get("persistentId", ""),
            success=True,
            message=json.dumps(result),
            status_code=response.status_code,
            api_url=str(response.url),
        )
        if publish:
            self.publish_dataset(dissemination_result)
        return dissemination_result

    def publish_dataset(self, dissemination_result: DataverseDisseminationResult) -> None:
        """Publish a dataset after its files have been attached."""
        publish_url = (
            f"{self.dataverse_config.dataverse_host.rstrip('/')}/api/datasets/"
            ":persistentId/actions/:publish"
        )
        publish_params = {
            "persistentId": dissemination_result.pid,
            "type": "major",
            "assureIsIndexed": "true",
        }
        for attempt in range(30):
            publish_response = self.session.post(
                publish_url,
                headers=self._headers,
                params=publish_params,
            )
            try:
                publish_result = self._response_result(publish_response)
                break
            except requests.HTTPError as error:
                if (
                    publish_response.status_code != 409
                    or "awaiting indexing" not in publish_response.text.lower()
                    or attempt == 29
                ):
                    raise
                time.sleep(1)
        dissemination_result.message = json.dumps(publish_result)
        dissemination_result.status_code = publish_response.status_code
        dissemination_result.api_url = str(publish_response.url)

    def create_dataset(
        self,
        dataverse: str,
        projection: DataversePublicationProjection,
    ) -> DataverseDisseminationResult:
        return self.create_dataset_from_dict(dataverse, projection.to_dataverse_payload())

    def upload_jsonld_file(
        self,
        dataset_pid: str,
        document: dict | str,
        filename: str = "hew-resource.jsonld",
    ) -> dict:
        """Attach the original HEW JSON-LD document to an existing dataset."""
        content = document if isinstance(document, str) else json.dumps(document, indent=2)
        headers = {}
        if self.dataverse_config.api_key:
            headers["X-Dataverse-key"] = self.dataverse_config.api_key
        response = self.session.post(
            f"{self.dataverse_config.dataverse_host.rstrip('/')}/api/datasets/:persistentId/add",
            headers=headers,
            params={"persistentId": dataset_pid},
            files={"file": (filename, content.encode("utf-8"), "application/ld+json")},
        )
        return self._response_result(response)


    def add_file_to_dataverse(self, dataset_pid:str, file_path:str):
        """
        Add the given data to a dataverse dataset as a child file
        :param dataset_pid: the doi of the dataset to add the file to
        :param file_path: the path to the file in storage that will be uploaded
        :return: None
        """

        logger.info(f"add file to dataverse:  {dataset_pid}, {file_path}")
        headers = {}
        if self.dataverse_config.api_key:
            headers["X-Dataverse-key"] = self.dataverse_config.api_key
        with open(file_path, "rb") as file:
            response = self.session.post(
                f"{self.dataverse_config.dataverse_host.rstrip('/')}/api/datasets/:persistentId/add",
                headers=headers,
                params={"persistentId": dataset_pid},
                files={"file": (os.path.basename(file_path), file)},
            )
            self._response_result(response)

