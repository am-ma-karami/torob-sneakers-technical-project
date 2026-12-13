import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ProductImage } from './Shared';
describe('product photo recovery', () => {
  it('tries each distinct verified model candidate once then shows a placeholder', () => {
    render(<ProductImage src="/bad.jpg" fallbacks={['/bad.jpg','/model.jpg']} name="Shoe" />);
    fireEvent.error(screen.getByRole('img'));
    expect(screen.getByRole('img')).toHaveAttribute('src','/model.jpg');
    expect(screen.getByRole('img')).toHaveAccessibleName(/تصویر عمومی مدل/);
    fireEvent.error(screen.getByRole('img'));
    expect(screen.getByRole('img')).toHaveAccessibleName(/در دسترس نیست/);
  });
  it('recovers when source changes after an error', () => {
    const {rerender}=render(<ProductImage src="/bad.jpg" name="Shoe" />);
    fireEvent.error(screen.getByRole('img'));
    rerender(<ProductImage src="/valid.jpg" name="Shoe" />);
    expect(screen.getByRole('img')).toHaveAttribute('src','/valid.jpg');
  });
  it('never replaces an explicit edition with a general model', () => {
    render(<ProductImage src="/edition.jpg" fallbacks={['/model.jpg']} exactVariant name="Edition" />);
    fireEvent.error(screen.getByRole('img'));
    expect(screen.getByRole('img')).toHaveAccessibleName(/در دسترس نیست/);
  });
});

it('comparison uses general photo only when no colorway is selected', async () => {
  const {ComparisonPhoto} = await import('./ComparisonPhoto');
  const {rerender} = render(<ComparisonPhoto shoeId={40255} src="/bad.jpg" modelImage="/model.jpg" name="Shoe" />);
  fireEvent.error(screen.getByRole('img'));
  expect(screen.getByRole('img')).toHaveAttribute('src','/model.jpg');
  rerender(<ComparisonPhoto shoeId={40255} variantKey="explicit" src="/edition.jpg" modelImage="/model.jpg" name="Shoe" />);
  fireEvent.error(screen.getByRole('img'));
  expect(screen.getByRole('img')).toHaveAccessibleName(/در دسترس نیست/);
});
