import csv
import asyncio

import aiohttp
import aiofiles
from bs4 import BeautifulSoup
from aiocsv import AsyncWriter


async def save_html() -> None:
    async with aiohttp.ClientSession() as session:
        async for i in range(51):
            with open(f"html/sales_{i}.html", "w") as f:
                async with session.get(f"https://www.gumtree.com/for-sale/uk/page{i}") as response:
                    f.write(await response.text())


def parse_product_links() -> None:
    all_a_tag_texts = []

    for page in range(51):
        soup = BeautifulSoup(open(f"html/sales_{page}.html"), "lxml")
        a_tags = soup.find_all("a", class_="e25keea16")

        for a_tag in a_tags:
            all_a_tag_texts.append(a_tag["href"])

    with open("product_links.txt", "w") as f:
        f.write("\n".join(all_a_tag_texts))


async def write_page_data(session: aiohttp.ClientSession, 
                          product_link: str, 
                          product_links: set):
    async with session.get(product_link) as response:
        print(product_link)
        soup = BeautifulSoup(await response.text(), "lxml")

        if (seller_name := soup.find("h2", class_="seller-rating-block-name")) is not None:
            seller_name = seller_name.text
        if (product_title := soup.find("h1", class_="css-1utqs9u-header-block")) is not None:
            product_title = product_title.text
        if (product_price := soup.find("h3", class_="css-1e2uwmb-header-block")) is not None:
            product_price = product_price.text
        if (product_description := soup.find("p", class_="css-25meqj-description")) is not None:
            product_description = product_description.text

        product_links.add(
            (seller_name, product_title, product_price, product_description)
        )



async def parse_product_data() -> None:
        async with aiofiles.open("product_links.txt") as product_links_file:
            async with aiofiles.open("product_info.csv", "w") as product_infos_file:
                product_info_writer = AsyncWriter(product_infos_file)
                await product_info_writer.writerow(
                    ("Seller name", "Product title", "Product price", "Product description")
                )

                async with aiohttp.ClientSession() as session:
                    async with asyncio.TaskGroup() as tg:
                        product_links = set()
                        async for product_link in product_links_file:
                            product_link = "https://www.gumtree.com" + product_link.replace(",\n", "")
                            tg.create_task(write_page_data(session, product_link, product_links))

                        await product_info_writer.writerows(product_links)
        

async def main() -> None:
    await parse_product_data()


if __name__ == "__main__":
    asyncio.run(main())
