import logging
import time

import requests

from src import bills, log_config, parliaments, statuses

log_config.configure_logging()

WAIT_SECONDS = 1
MAX_FAILED_STATUS_SHARE = 0.05


def main():
    logging.info(
        "Starting the extraction process for parliament data from the URL: "
        + parliaments.PARLIAMENTS_URL
    )
    parliament_html_content = parliaments.extract()
    time.sleep(WAIT_SECONDS)
    parliament_data = parliaments.transform(parliament_html_content)
    logging.info(
        f"Parliament data extraction and transformation completed. {len(parliament_data)} records extracted."
    )

    parliaments.load(parliament_data)
    logging.info(
        f"Parliament data saved to '{parliaments.CSV_FILENAME}' successfully!"
    )

    all_bill_data = []
    logging.info("Starting the extraction process for bill data.")

    for parliament in parliament_data:
        logging.info(
            f"Extracting bill data for {parliament.url} from {parliament.url}"
        )

        bill_html_content = bills.extract(parliament.url)
        time.sleep(WAIT_SECONDS)
        bill_data = bills.transform(parliament.url, bill_html_content)
        all_bill_data.extend(bill_data)
    logging.info(
        f"Bill data extraction and transformation completed. {len(all_bill_data)} records extracted."
    )

    if not all_bill_data:
        raise RuntimeError("No bills were parsed; not overwriting the saved data.")

    bills.load(all_bill_data)
    logging.info(
        f"Detailed bill data saved to '{bills.CSV_FILENAME}' successfully!"
    )


    all_status_data = []
    failed_statuses = 0
    logging.info("Starting the extraction process for status data.")
    for bill in all_bill_data:
        logging.info(
            f"Extracting status data for Bill {bill.bill_number}, {bill.bill_title}, {bill.parliament} from {bill.url_title+statuses.STATUS_URL_SUFFIX}"
        )

        try:
            status_html_content = statuses.extract(bill.url_title)
        except requests.RequestException as error:
            logging.warning(f"Skipping status for Bill {bill.bill_number} in {bill.parliament}: {error}")
            failed_statuses += 1
            time.sleep(WAIT_SECONDS)
            continue
        time.sleep(WAIT_SECONDS)
        status_data = statuses.transform(bill.parliament, bill.bill_number, bill.bill_title, status_html_content)
        all_status_data.extend(status_data)
    logging.info(f"Status data extraction and transformation completed. {len(all_status_data)} records extracted.")
    if failed_statuses > MAX_FAILED_STATUS_SHARE * len(all_bill_data):
        raise RuntimeError(
            f"Status pages failed for {failed_statuses} of {len(all_bill_data)} bills; not saving."
        )

    statuses.load(all_status_data)
    logging.info(f"Status data saved to '{statuses.CSV_FILENAME}' successfully!")



if __name__ == "__main__":
    main()
