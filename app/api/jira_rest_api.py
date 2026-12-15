# TODO: Needs refactoring
# Use OOP, ABC class, write an andapter for Jira specifically
import io
import aiohttp
from settings import JIRA_HOME, JIRA_USERNAME, JIRA_PASSWORD
import logging


SESSION_COOKIE = None


class JiraFailure(Exception):

    def __init__(self):
        self.message = "Something went wrong with Jira integration!"

    def __str__(self):
        return self.message


async def get_jira_cookie():
    """Function that retrieves JSESSIONID cookie"""

    global SESSION_COOKIE

    url = f"{JIRA_HOME}/rest/auth/1/session"
    headers = {"Content-Type": "application/json"}
    json = {
        "username": JIRA_USERNAME,
        "password": JIRA_PASSWORD
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(
            url=url,
            headers=headers,
            json=json
        ) as response:
            if response.status in {200, 201}:
                data = await response.json()
                SESSION_COOKIE = data.get('session')
                return data
            else:
                logging.error(f"Failed to get cookie, {response.status} {response.text()}")
                return None


async def get_session_headers() -> dict | None:
    """Function that returns headers with the current Jira session cookie,
    authenticating first if the cookie is not set yet"""

    if not SESSION_COOKIE:
        logging.info("Session cookie is not set. Trying to authenticate...")
        await get_jira_cookie()

    if not SESSION_COOKIE:
        logging.error("Authentication failed.")
        return None

    return {'Cookie': f"{SESSION_COOKIE['name']}={SESSION_COOKIE['value']}"}


async def _post_issue(issue_data: dict) -> tuple[int, dict | None, str]:
    """Function that sends issue creation request,
    returns response status, payload and error text"""

    headers = await get_session_headers()
    if headers is None:
        return 0, None, "authentication failed"

    headers['Content-Type'] = 'application/json'

    async with aiohttp.ClientSession() as session:
        async with session.post(
            url=f"{JIRA_HOME}/rest/api/2/issue",
            headers=headers,
            json={"fields": issue_data}
        ) as response:
            if response.status in {200, 201}:
                return response.status, await response.json(), ""
            return response.status, None, await response.text()


async def create_jira_issue(issue_data: dict, retries=2):
    """Function that creates a Jira issue using JSESSIONID cookie"""

    for attempt in range(retries):
        status, data, error = await _post_issue(issue_data)

        if status in {200, 201}:
            logging.info(f"Issue created with key {data['key']}.")
            return data['key']

        if status == 401:
            logging.info(f"Session expired. Refreshing session... (Attempt {attempt + 1}/{retries})")
            await get_jira_cookie()
            continue

        if status == 400:
            logging.error(f"Input is invalid! {status} {error}")
            raise JiraFailure

        logging.error(f"Failed to create issue! {status} {error}")
        raise JiraFailure

    logging.error("Re-authentication failed. Cannot create issue.")
    raise JiraFailure


def _build_attachments_form(attachments: list[tuple[io.BytesIO, str]]) -> aiohttp.FormData:
    """Function that builds a multipart form with the given attachments"""

    # About multiform and name "file"
    # https://docs.atlassian.com/software/jira/docs/api/REST/9.12.9/#api/2/issue/{issueIdOrKey}/attachments-addAttachment

    form = aiohttp.FormData()

    for file_bytes, filename in attachments:
        file_bytes.seek(0)
        form.add_field(
            "file",  # This "file" name
            file_bytes,
            filename=filename
        )

    return form


async def upload_jira_issue_attachments(
    issue_key: str,
    attachments: list[tuple[io.BytesIO, str]],
    retries=3
):
    """Function that uploads attachments to specified Jira issue"""

    url = f"{JIRA_HOME}/rest/api/2/issue/{issue_key}/attachments"

    for attempt in range(retries):
        headers = await get_session_headers()
        if headers is None:
            return None

        headers['X-Atlassian-Token'] = 'no-check'

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url=url,
                headers=headers,
                data=_build_attachments_form(attachments)
            ) as response:
                if response.status in {200, 201}:
                    logging.info("Image/s successfully updated.")
                    return await response.json()

                if response.status == 401:
                    logging.info(f"Session expired. Refreshing session... (Attempt {attempt + 1}/{retries})")
                    await get_jira_cookie()
                    continue

                if response.status == 403:
                    logging.error(
                        "Attachments are disabled or you don't have permission "
                        "to add attachments to this issue."
                    )
                    return None

                if response.status == 404:
                    logging.error(
                        f"Issue is not found, the user does not have permission to view it, "
                        f"or the attachments exceeds the max size.\n{await response.text()}"
                    )
                    return None

                logging.error(f"Failed to upload attachment! {response.status} {await response.text()}")
                raise JiraFailure

    raise JiraFailure


async def get_jira_issue_last_comment(issue_key: str) -> str:
    """Function that gets last issue comment by issue key"""

    headers = await get_session_headers()
    if headers is None:
        return None

    url = f"{JIRA_HOME}/rest/api/2/issue/{issue_key}/comment"

    async with aiohttp.ClientSession() as session:
        async with session.get(url=url, headers=headers) as response:
            if response.status in {200, 201}:
                data = await response.json()
                if data["comments"]:
                    last_comment = max(data["comments"], key=lambda c: c["created"])["body"]
                    logging.info(f"Get comments for {issue_key}.")
                    return last_comment
                else:
                    logging.info(f"No comments for {issue_key}.")
                    return None
            elif response.status == 404:
                logging.error("Issue key does not exist or you don't have permission to view issue")
                return None
            else:
                logging.error(f"Failed to get comments {response.status} {await response.text()}")
                raise JiraFailure
