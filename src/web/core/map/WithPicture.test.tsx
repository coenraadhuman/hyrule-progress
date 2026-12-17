import { expect, test } from 'bun:test';
import { render } from '@testing-library/preact';
import { WithPicture } from './WithPicture.tsx';

test('a picture stands on the left, the text beside it as it would be without one', () => {
  const { container } = render(<WithPicture src="/assets/fake/pictures/Enemy_Ogre.webp?v=7"><h3>Blue Ogre</h3></WithPicture>);

  const [left, text] = [...(container.firstElementChild?.children ?? [])];
  expect(left.querySelector('img')?.getAttribute('src')).toBe('/assets/fake/pictures/Enemy_Ogre.webp?v=7');
  expect(text.innerHTML).toBe('<h3>Blue Ogre</h3>');
});

test('without a picture only the text', () => {
  const { container } = render(<WithPicture src={null}><h3>Blue Ogre</h3></WithPicture>);

  expect(container.innerHTML).toBe('<h3>Blue Ogre</h3>');
});
