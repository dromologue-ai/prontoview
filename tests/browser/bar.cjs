// The panels of the bar (change 093), worked as a person works them: what is in one is out of sight until it is opened.
const opened = async (page, name) => {
  const button = `[data-menu="${name}"]`;
  if (await page.getAttribute(button, 'aria-expanded') !== 'true') await page.click(button);
};
const closed = async (page, name) => { if (await page.getAttribute(`[data-menu="${name}"]`, 'aria-expanded') === 'true') await page.keyboard.press('Escape'); };
/** Press something in a panel ("view", "about" or "actions"), and close it again if the press left it open. */
const press = async (page, name, selector) => { await opened(page, name); await page.click(selector); await closed(page, name); };
/** Open the details of the term in focus, if they are closed. */
const details = async page => { if (await page.isHidden('#detail-pane')) await page.click('.details-toggle'); };
module.exports = { opened, closed, press, details };
